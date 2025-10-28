import os
from jinja2 import Template
import pdflatex

# Sample data
data = {
    "company_name": "This is a company name",
    "tagline": "This is a tagline",
    "recommendation": "Here is my recommendation.",
    "bill_gurley_analysis": ["hello", "hi"],
    "basics": {
        "product_live": "Yes"
    }
}

# Load the LaTeX template
with open("./data/review_template.tex", "r") as file:
    latex_template = file.read()

# Render the LaTeX with data
template = Template(latex_template)
rendered_latex = template.render(data)


pdfl = pdflatex.PDFLaTeX.from_binarystring(rendered_latex.encode(), "filename")

pdf, log, completed_process = pdfl.create_pdf(keep_pdf_file=False, keep_log_file=False)

with open("review.pdf", "wb") as f:
    f.write(pdf)

print("PDF generated as review.pdf")