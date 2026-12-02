FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY . .
RUN python train.py
ENV HOST=0.0.0.0 PORT=5000
EXPOSE 5000
# One worker (live stream + simulator share memory); each open dashboard holds one SSE thread.
CMD ["gunicorn","-w","1","--threads","64","-b","0.0.0.0:5000","run:app"]
