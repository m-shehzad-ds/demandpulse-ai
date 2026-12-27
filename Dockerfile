FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src src
COPY dashboard dashboard
COPY .streamlit .streamlit
COPY data/sku_daily.csv data/sku_daily.csv
COPY artifacts artifacts
RUN python -m demandpulse.v2store && useradd -r -m demandpulse && chown -R demandpulse:demandpulse /app
USER demandpulse
EXPOSE 8501 8000
CMD ["python","-m","streamlit","run","dashboard/app.py","--server.address","0.0.0.0","--server.port","8501"]
