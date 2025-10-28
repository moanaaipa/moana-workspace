FROM python:3.12

RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs \
    texlive-latex-base \
    texlive-latex-extra \
    texlive-fonts-recommended \
    texlive-lang-european \
    texlive-lang-cyrillic \
    libreoffice \
    libmagic1 \
    ffmpeg \
    wkhtmltopdf \
    openjdk-17-jre \
    && apt-get clean && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY . .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install pdflatex==0.1.3 --no-deps

EXPOSE 8000