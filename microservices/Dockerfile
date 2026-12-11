FROM eclipse-temurin:17-jre-jammy
ARG MODULE
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home app
WORKDIR /app
COPY ${MODULE}/target/${MODULE}-1.0.0-SNAPSHOT.jar /app/application.jar
USER 10001:10001
ENTRYPOINT ["java","-jar","/app/application.jar"]
