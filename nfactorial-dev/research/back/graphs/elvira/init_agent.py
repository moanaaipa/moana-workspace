from sqlalchemy import create_engine
from graphs.base import Graph
from models import Agent
from models.agent import Status, AgentType
from core.config import config
from sqlalchemy.schema import CreateSchema

class AgentInitGraph(Graph):
    """
    Create a new agent and initialize it
    """

    graph_version = "InitAgentGraph"

    def run(self, user_id: str, language: str) -> str:
        prompts = [
            {
                "icon": "💰",
                "prompt": "Составь отчёт о ежемесячных доходах, расходах и чистой прибыли за последние 3 месяца по данным банковских выписок. Отобрази динамику на графике.",
                "name": "Подробный фин. отчёт за 3 месяца"
            },
            {
                "icon": "📈",
                "prompt": "Определи топ-10 самых прибыльных продуктов или услуг, исходя из данных о продажах. Покажи долю каждого продукта на диаграмме и спрогнозируй, как может измениться спрос в следующем квартале.",
                "name": "Топ прибыльных продуктов"
            },
            {
                "icon": "💳",
                "prompt": "Проанализируй корпоративные карты и найди категории расходов, где мы тратим больше всего: командировки, софт, маркетинг и т.д. Визуализируй с помощью круговой диаграммы.",
                "name": "Категории расходов по корпоративным картам"
            },
            {
                "icon": "🕵️",
                "prompt": "Найди аномальные или подозрительные транзакции в банковских выписках за последние полгода. Укажи время, сумму и возможную причину аномалии.",
                "name": "Поиск подозрительных транзакций"
            }
        ]

        agent = Agent(
            status=Status.PARSING, 
            progress=0, 
            user_id=user_id,
            prompt="Be useful to the user",
            type=AgentType.ELVIRA,
            name="Kaspi Аналитик",
            faq=prompts,
            language=language
        )
        self.db.add(agent)

        self.db.commit()
                
        engine = create_engine(config.BA_AI_DB_URL)

        with engine.begin() as connection:
            
            schema_name = f"schema_{agent.id}"
            schema_name = schema_name.replace('-', '_')

            connection.execute(CreateSchema(schema_name))

        return agent.id