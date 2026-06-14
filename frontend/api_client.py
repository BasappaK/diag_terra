import requests
import pandas as pd
import io

API_BASE_URL = "http://127.0.0.1:8000/api"

def start_parse(folder_path: str) -> bool:
    try:
        response = requests.post(f"{API_BASE_URL}/start-parse", json={"folder_path": folder_path})
        if response.status_code == 200:
            return True
    except Exception as e:
        pass
    return False

def get_status() -> dict:
    try:
        response = requests.get(f"{API_BASE_URL}/status")
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        pass
    return {
        "is_processing": False,
        "processing_complete": False,
        "logs": [],
        "has_data": False,
        "error_message": "Failed to connect to backend service"
    }

def get_dataframe() -> pd.DataFrame:
    try:
        response = requests.get(f"{API_BASE_URL}/data")
        if response.status_code == 200:
            records = response.json().get("data", [])
            if not records:
                return None
            df = pd.DataFrame(records)
            # Restore original index column from backend if present
            if "index" in df.columns:
                df.set_index("index", inplace=True)
            return df
    except Exception as e:
        pass
    return None

def update_row(index: int, comments: str, issue_status: str, author: str) -> bool:
    try:
        payload = {
            "index": int(index),
            "Comments": comments,
            "Issue_Status": issue_status,
            "Author": author
        }
        response = requests.post(f"{API_BASE_URL}/update-row", json=payload)
        return response.status_code == 200
    except Exception as e:
        pass
    return False

def reset_backend() -> bool:
    try:
        response = requests.post(f"{API_BASE_URL}/reset")
        return response.status_code == 200
    except Exception as e:
        pass
    return False

def export_excel() -> bytes:
    try:
        response = requests.get(f"{API_BASE_URL}/export")
        if response.status_code == 200:
            return response.content
    except Exception as e:
        pass
    return None
