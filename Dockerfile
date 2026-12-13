
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py ingest.py .
COPY 11_Marketing_and_Sales_Management_Student_Module_3_Sep_24_1_1 (1).pdf /app/11_Marketing_and_Sales_Management_Student_Module_3_Sep_24_1_1 (1).pdf

ENV TEXTBOOK_PDF=/app/11_Marketing_and_Sales_Management_Student_Module_3_Sep_24_1_1 (1).pdf
ENV TEXTBOOK_DB=/data/11_Marketing_and_Sales_Management_Student_Module_3_Sep_24_1_1 (1).sqlite

EXPOSE 8000

CMD ["python", "server.py"]
