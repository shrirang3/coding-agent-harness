FROM python:3.14-slim
RUN pip install --no-cache-dir "openai>=2.15.0" && useradd --create-home agent
COPY app /opt/harness/app
ENV PYTHONPATH=/opt/harness
USER agent
WORKDIR /workspace
ENTRYPOINT ["python", "-P", "-m", "app.main"]