"""Read-only load example. Use only against an approved test environment."""

from locust import HttpUser, between, task


class ReadOnlyUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def health(self):
        with self.client.get("/health", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
