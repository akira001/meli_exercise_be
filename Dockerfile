# Start from an official Python image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y build-essential

# Install Poetry
RUN pip install --upgrade pip \
    && pip install poetry uv pre-commit

# Copy project files
COPY . .

# Install dependencies
RUN poetry self add poetry-plugin-export \
    && poetry export -f requirements.txt --output requirements.txt \
    && poetry run uv pip install -r requirements.txt

# (Optional) Install pre-commit hooks (runs once on build; not needed in production image, but included for dev image)
RUN pre-commit install || true

# Expose the app port
EXPOSE 8000

# Set environment variables file location (if using .env)
# COPY .env .env  # Uncomment if you have a .env file to include

# Start the application
CMD ["uvicorn", "src.main:main_app", "--host", "0.0.0.0", "--port", "8000"]
