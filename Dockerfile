FROM miniconda3:latest

SHELL ["bash", "-lc"]

# Create the conda environment and install base dependencies.
RUN conda create -y -n lca-v2 python=3.10 \
    && conda install -y -n lca-v2 -c conda-forge \
       pythonocc-core vtk fastapi uvicorn pydantic click \
    && conda clean -afy

WORKDIR /app

# Install Python dependencies leveraging Docker layer caching.
COPY requirements.txt /app/
RUN conda run -n lca-v2 pip install --no-cache-dir -r requirements.txt

# Copy application source.
COPY . /app

EXPOSE 8000

CMD ["conda", "run", "--no-capture-output", "-n", "lca-v2", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
