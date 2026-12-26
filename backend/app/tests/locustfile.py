from locust import HttpUser, task, between


class KrikbuzzFanUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def get_match(self):
        self.client.get("/api/matches/demo")

    @task(2)
    def get_balls(self):
        self.client.get("/api/matches/demo/balls?since=0")

    @task(1)
    def get_leaderboard(self):
        self.client.get("/api/matches/demo/leaderboard")
