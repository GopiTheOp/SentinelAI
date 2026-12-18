FROM python:3.12-slim
WORKDIR /desk
COPY app.py desk.py template.html ./
ENV BIND=0.0.0.0
CMD ["python","desk.py"]
