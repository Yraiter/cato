# ---- Build stage: compile and package the Spring Boot fat jar ----
FROM eclipse-temurin:21-jdk AS build
WORKDIR /src

# Copy the Gradle wrapper and build scripts first so dependency resolution is
# cached in its own layer and only re-runs when these files change.
COPY gradlew settings.gradle build.gradle ./
COPY gradle ./gradle
RUN ./gradlew --no-daemon dependencies >/dev/null 2>&1 || true

# Now copy the sources and build the runnable jar (tests run in CI, not here).
COPY src ./src
RUN ./gradlew --no-daemon clean bootJar -x test

# ---- Runtime stage: slim JRE image with just the jar ----
FROM eclipse-temurin:21-jre AS runtime
WORKDIR /app

# Run as a non-root user.
RUN useradd --create-home --uid 10001 appuser
USER appuser

COPY --from=build /src/build/libs/*-SNAPSHOT.jar app.jar

EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
