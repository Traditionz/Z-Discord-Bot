FROM python:3.12-slim-bookworm

WORKDIR /app

# FFmpeg is required for discord.py voice features.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py main.py ./
COPY cogs/ cogs/
COPY database/ database/
COPY helpers/ helpers/
COPY services/ services/

CMD ["python", "main.py"]
