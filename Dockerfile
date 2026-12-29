FROM python:3.13-slim
# Uygulama yönetici (root) olarak çalışmaz
RUN useradd --uid 10001 --no-create-home uygulama && mkdir /veri && chown uygulama /veri
COPY app.py /app.py
USER uygulama
EXPOSE 8080
CMD ["python", "/app.py"]
