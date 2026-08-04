# syntax=docker/dockerfile:1
FROM apache/spark:3.5.5-java17-python3

USER root
WORKDIR /opt/spark-jobs

RUN python3 -m pip install --no-cache-dir \
    redis==5.2.1 \
    influxdb-client==1.48.0 \
    minio==7.2.15 \
    python-dotenv==1.1.0

# Pre-fetch Kafka connector jars into Spark jars (avoid runtime Ivy as spark user)
RUN curl -fsSL -o /opt/spark/jars/spark-sql-kafka-0-10_2.12-3.5.5.jar \
      https://repo1.maven.org/maven2/org/apache/spark/spark-sql-kafka-0-10_2.12/3.5.5/spark-sql-kafka-0-10_2.12-3.5.5.jar \
 && curl -fsSL -o /opt/spark/jars/spark-token-provider-kafka-0-10_2.12-3.5.5.jar \
      https://repo1.maven.org/maven2/org/apache/spark/spark-token-provider-kafka-0-10_2.12/3.5.5/spark-token-provider-kafka-0-10_2.12-3.5.5.jar \
 && curl -fsSL -o /opt/spark/jars/kafka-clients-3.4.1.jar \
      https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.4.1/kafka-clients-3.4.1.jar \
 && curl -fsSL -o /opt/spark/jars/commons-pool2-2.11.1.jar \
      https://repo1.maven.org/maven2/org/apache/commons/commons-pool2/2.11.1/commons-pool2-2.11.1.jar

COPY streaming ./streaming
COPY .env.docker ./.env

ENV PYTHONPATH=/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip:/opt/spark-jobs
ENV PYSPARK_PYTHON=python3
ENV PATH="/opt/spark/bin:${PATH}"

RUN mkdir -p /tmp/spark-checkpoints \
 && chown -R spark:spark /opt/spark-jobs /tmp/spark-checkpoints

USER spark
WORKDIR /opt/spark-jobs
CMD ["python3", "-m", "streaming.job_clickstream"]
