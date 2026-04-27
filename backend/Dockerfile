# Use the official Python runtime image
FROM python:3.13-slim AS builder
 

# Install system dependencies required for compiling dbus-python
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
	build-essential \
    pkg-config \
    libdbus-1-dev \
	libglib2.0-dev \
    && rm -rf /var/lib/apt/lists/*

# Create the app directory
RUN mkdir /app
 
# Set the working directory inside the container
WORKDIR /app
 
# Set environment variables 
# Prevents Python from writing pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1
#Prevents Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1 
 
# Upgrade pip
RUN pip install --upgrade pip 
 
# Copy the Django project  and install dependencies
COPY requirements.txt  /app/
 
# run this command to install all dependencies 
RUN pip install --no-cache-dir -r requirements.txt
 
# Copy the Django project to the container
COPY . /app/
 
# Expose the Django port
EXPOSE 8000
 
# Run the ASGI application with Daphne.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "core.asgi:application"]
