FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY run.py config.yaml data.csv ./

CMD ["sh", "-c", "python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log; EXIT_CODE=$?; cat metrics.json 2>/dev/null || true; exit $EXIT_CODE"]
