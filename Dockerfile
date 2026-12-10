FROM mcr.microsoft.com/playwright/python:v1.49.0-noble
WORKDIR /app
RUN pip install --no-cache-dir playwright==1.49.0
COPY courses.py load_db.py make_grid.py ./
CMD ["sh", "-c", "python courses.py && python load_db.py && python make_grid.py"]
