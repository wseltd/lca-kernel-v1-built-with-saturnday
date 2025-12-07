# Use an official lightweight Python image.
FROM python:3.10-slim

# Install system dependencies required for pythonocc-core and VTK.
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        libgl1-mesa-dev \
        libglu1-mesa-dev \
        libvtk9-dev \
        && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy only requirements first to leverage Docker cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code.
COPY . .

# Expose the default FastAPI port.
EXPOSE 8000

# Command to run the FastAPI server.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
