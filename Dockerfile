FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt web.txt ./
RUN python -m pip install --no-cache-dir -r web.txt
COPY . .
RUN python -B -m pytest -q
EXPOSE 8501
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.headless=true","--browser.gatherUsageStats=false"]
