FROM public.ecr.aws/lambda/python:3.12

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# scripts/deploy.ps1 copies the repo's core/ next to this file before building.
COPY core/ ${LAMBDA_TASK_ROOT}/core/
COPY analyze_handler.py push.py ${LAMBDA_TASK_ROOT}/

CMD ["analyze_handler.handler"]
