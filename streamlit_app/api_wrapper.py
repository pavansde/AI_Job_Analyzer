import requests
import os

API_BASE_URL = os.getenv("API_URL", "http://localhost:8000/api/v1")

class APIClient:
    @staticmethod
    def upload_resume(user_id: int, text: str):
        url = f"{API_BASE_URL}/upload_resume"
        payload = {"user_id": user_id, "text": text}
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def submit_job(user_id: int, text: str):
        url = f"{API_BASE_URL}/submit_job"
        payload = {"user_id": user_id, "text": text}
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def match(resume_id: int, job_id: int):
        url = f"{API_BASE_URL}/match"
        payload = {"resume_id": resume_id, "job_id": job_id}
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def rewrite(resume_id: int, version_id: int, bullet_text: str, missing_skills: list):
        url = f"{API_BASE_URL}/rewrite"
        payload = {
            "resume_id": resume_id,
            "version_id": version_id,
            "bullet_text": bullet_text,
            "missing_skills": missing_skills
        }
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def approve(resume_id: int, version_id: int):
        url = f"{API_BASE_URL}/approve"
        payload = {"resume_id": resume_id, "version_id": version_id}
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_history(resume_id: int):
        url = f"{API_BASE_URL}/history/{resume_id}"
        response = requests.get(url)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def get_strategic_insight(resume_id: int, job_id: int):
        url = f"{API_BASE_URL}/strategic_insight"
        payload = {"resume_id": resume_id, "job_id": job_id}
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    @staticmethod
    def simulate_rewrite(resume_id: int, job_id: int, skills_to_inject: list):
        url = f"{API_BASE_URL}/simulate_rewrite"
        payload = {
            "resume_id": resume_id, 
            "job_id": job_id, 
            "skills_to_inject": skills_to_inject
        }
        response = requests.post(url, json=payload)
        response.raise_for_status()
        return response.json()
