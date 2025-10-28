import tempfile

import markdown
import pdfkit

from pygments.formatters import HtmlFormatter
from markdown.extensions.codehilite import CodeHiliteExtension



def markdown_to_pdf_bytes(md: str) -> bytes:

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as pdf_temp_file:
        
        html_content = markdown.markdown(
            md,
            extensions=["fenced_code", "tables", CodeHiliteExtension(linenums=False)],
            tab_length=2,
        )

        style = HtmlFormatter(style="default").get_style_defs('.codehilite')

        # Build full HTML with a custom template
        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Markdown to PDF</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            line-height: 1.6;
            margin: 20px;
            font-size: 14px;
        }}
        .codehilite {{
            background-color: #f4f4f4;
            padding: 10px;
            border-radius: 5px;
            overflow-x: auto;
        }}
        {style}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""
        print(html_content)
        pdfkit.from_string(html_content, pdf_temp_file.name)

        pdf_temp_file.seek(0)
        pdf_bytes = pdf_temp_file.read()

    return pdf_bytes

# pdf_bytes = markdown_to_pdf_bytes(summary)

# with open("summary.pdf", "wb") as f:
#     f.write(pdf_bytes)