from contextlib import contextmanager
from copy import deepcopy
import io

import paramiko
from sshtunnel import SSHTunnelForwarder
import tiktoken

from .base import IntegrationDataRetriever
from .clients import BaseClient, SqlAlchemyClient, ClickHouseClient


class SQLDataRetriever(IntegrationDataRetriever):

    @contextmanager
    def external_connection_context(self, configs: dict):
        """
        Set up external connections if configured.
        Updates the original config in place. For example, if an SSH tunnel is requested,
        the tunnel is opened, the connection string is updated to use the tunnel,
        and then control is yielded.
        """
        tunnel = None

        new_configs = deepcopy(configs)
        
        if new_configs.get("external_connection") == "ssh_tunnel":
            creds = new_configs["creds"]
            ssh_host = creds["ssh_host"]
            ssh_port = creds["ssh_port"]
            ssh_user = creds["ssh_username"]
            
            if "ssh_password" in creds:
                ssh_password = creds["ssh_password"]
            else:
                ssh_password = None
                          
            if "ssh_private_key" in creds:
                private_key_file = io.StringIO(creds["ssh_private_key"])
                ssh_key = paramiko.Ed25519Key(file_obj=private_key_file)
            else:
                ssh_key = None

            db_host = creds["db_host"]
            db_port = creds["db_port"]

            tunnel = SSHTunnelForwarder(
                (ssh_host, ssh_port),
                ssh_username=ssh_user,
                ssh_password=ssh_password,
                ssh_pkey=ssh_key,
                remote_bind_address=(db_host, db_port),
            )
            tunnel.start()
            local_port = tunnel.local_bind_port

            # Update the connection string in place.
            creds["connection_string"] = (
                creds["connection_string"]
                .replace(db_host, "127.0.0.1")
                .replace(str(db_port), str(local_port))
            )

        try:
            yield new_configs
        finally:
            if tunnel:
                tunnel.stop()

    def get_client(self, configs: dict) -> BaseClient:
        name = configs.get("integration_name")
        name_client_map = {
            "mysql": SqlAlchemyClient,
            "postgres": SqlAlchemyClient,
            "clickhouse": ClickHouseClient,
        }

        if name not in name_client_map:
            raise ValueError(f"Unsupported integration: {name}")

        return name_client_map[name](configs)

    def get_info(self):
        result = None

        configs = {
            "integration_name": self.integration.name,
            "creds": self.integration.creds,
            "external_connection": self.integration.external_connection,
        }

        with self.external_connection_context(configs) as new_configs:
            client = self.get_client(new_configs)
            result = client.get_info()

        return result

    def get_data(self, query) -> list:
        result = None

        configs = {
            "integration_name": self.integration.name,
            "creds": self.integration.creds,
            "external_connection": self.integration.external_connection,
        }

        with self.external_connection_context(configs) as new_configs:
            client = self.get_client(new_configs)
            result = client.query(query)

        return result

    def get_data_as_text(self, query, token_limit=8192) -> str:
        data = self.get_data(query)

        if not data:
            return ([], "No data found")

        encoding = tiktoken.encoding_for_model("gpt-4o")
        result_rows = []
        total_tokens = 0

        for row in data:
            row_text = str(row)
            row_tokens = encoding.encode(row_text)
            if total_tokens + len(row_tokens) > token_limit:
                break
            result_rows.append(row_text)
            total_tokens += len(row_tokens)

        if not result_rows:
            # fit first row partially
            row = str(data[0])
            row_tokens = encoding.encode(row)
            if len(row_tokens) > token_limit:
                row_tokens = row_tokens[:token_limit]
                row = encoding.decode(row_tokens)
            result = ""
            result += f"Total of {len(data)} rows found\n"
            result += f"Here is the truncated first row\n"
            result += row
            return result

        # at least one row fits token limit
        result = ""
        result += f"Total of {len(result_rows)} rows found\n"
        if len(result_rows) != len(data):
            result += f"Here are the first {len(result_rows)} rows\n"
        result += str(result_rows)

        return (data, result)
