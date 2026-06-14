import io
import threading
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import pandas as pd

from backend.parser import DiagnosticParser

app = FastAPI(title="Vehicle Diagnostics Parser Backend")
API_VERSION = "1.2.0"

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagnostics.db")

def load_from_db(db_path: str) -> Optional[pd.DataFrame]:
    if not os.path.exists(db_path):
        return None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' and name='diagnostics'")
        table_exists = cursor.fetchone()
        if not table_exists:
            conn.close()
            return None
        df = pd.read_sql_query("SELECT * FROM diagnostics", conn, index_col="index")
        conn.close()
        return df
    except Exception as e:
        print(f"Error loading from SQLite: {e}")
        return None

def save_to_db(df: pd.DataFrame, db_path: str):
    try:
        conn = sqlite3.connect(db_path)
        df.to_sql("diagnostics", conn, if_exists="replace", index=True, index_label="index")
        conn.close()
    except Exception as e:
        print(f"Error saving to SQLite: {e}")

# Try to load existing database on startup
initial_df = load_from_db(DB_PATH)
if initial_df is not None:
    state = {
        "dataframe": initial_df,
        "status_logs": [{
            "message": "Initialized application state from local database diagnostics.db.",
            "level": "success",
            "time": datetime.now().strftime("%H:%M:%S")
        }],
        "is_processing": False,
        "processing_complete": True,
        "error_message": None
    }
else:
    state = {
        "dataframe": None,  # pd.DataFrame
        "status_logs": [],  # List of log dicts
        "is_processing": False,
        "processing_complete": False,
        "error_message": None
    }

class ParseRequest(BaseModel):
    folder_path: str

class UpdateRowRequest(BaseModel):
    index: int
    Comments: str
    Issue_Status: str
    Author: str

def merge_and_deduplicate(existing_df: Optional[pd.DataFrame], new_df: pd.DataFrame) -> pd.DataFrame:
    if existing_df is None or existing_df.empty:
        return new_df
        
    id_cols = ["File", "Module", "Code", "Description", "Program name", "VIN Number"]
    
    # Ensure id_cols exist in both dataframes
    for col in id_cols:
        if col not in existing_df.columns:
            existing_df[col] = ""
        if col not in new_df.columns:
            new_df[col] = ""
            
    # Fill NaN to avoid matching issues
    existing_temp = existing_df[id_cols].fillna("").astype(str)
    new_temp = new_df[id_cols].fillna("").astype(str)
    
    # Generate unique string representations for each existing row
    existing_keys = existing_temp.apply(lambda row: "|".join(row), axis=1).tolist()
    existing_keys_set = set(existing_keys)
    
    new_keys = new_temp.apply(lambda row: "|".join(row), axis=1).tolist()
    
    # Keep only new parsed rows that do not exist in the database yet
    keep_indices = []
    for idx, key in enumerate(new_keys):
        if key not in existing_keys_set:
            keep_indices.append(idx)
            existing_keys_set.add(key)  # Prevent internal duplicates in new data
            
    filtered_new_df = new_df.iloc[keep_indices].copy()
    
    if not filtered_new_df.empty:
        # Concatenate existing database entries with the new filtered entries
        # ignore_index=True resets the index to 0, 1, 2, ...
        combined_df = pd.concat([existing_df, filtered_new_df], ignore_index=True)
        return combined_df
    else:
        return existing_df

def run_parsing(folder_path: str):
    global state
    try:
        parser = DiagnosticParser(folder_path)
        
        def log_callback(log_entry):
            state["status_logs"].append(log_entry)
            
        new_df = parser.parse_files(log_callback)
        
        # Load existing data from the database
        existing_df = load_from_db(DB_PATH)
        
        # Merge and deduplicate
        merged_df = merge_and_deduplicate(existing_df, new_df)
        
        state["dataframe"] = merged_df
        save_to_db(merged_df, DB_PATH)
        state["processing_complete"] = True
    except Exception as e:
        state["error_message"] = str(e)
        state["processing_complete"] = True
        state["status_logs"].append({
            "message": f"Error during parsing: {str(e)}",
            "level": "error",
            "time": datetime.now().strftime("%H:%M:%S")
        })
    finally:
        state["is_processing"] = False

@app.post("/api/start-parse")
def start_parse(payload: ParseRequest):
    global state
    if state["is_processing"]:
        return {"status": "already_processing"}
    
    state["is_processing"] = True
    state["processing_complete"] = False
    state["status_logs"] = []
    state["dataframe"] = None
    state["error_message"] = None
    
    thread = threading.Thread(target=run_parsing, args=(payload.folder_path,))
    thread.daemon = True
    thread.start()
    return {"status": "started"}

@app.get("/api/status")
def get_status():
    global state
    return {
        "is_processing": state["is_processing"],
        "processing_complete": state["processing_complete"],
        "logs": state["status_logs"],
        "has_data": state["dataframe"] is not None,
        "error_message": state["error_message"],
        "version": API_VERSION
    }

@app.get("/api/data")
def get_data():
    global state
    df = state["dataframe"]
    if df is None:
        return {"data": []}
    # Reset index to include row indices in JSON
    return {"data": df.reset_index().to_dict(orient="records")}

@app.post("/api/update-row")
def update_row(payload: UpdateRowRequest):
    global state
    df = state["dataframe"]
    if df is None:
        raise HTTPException(status_code=400, detail="No diagnostics data loaded")
    
    if payload.index not in df.index:
        raise HTTPException(status_code=400, detail="Index not found in dataset")
        
    df.loc[payload.index, "Comments"] = payload.Comments
    df.loc[payload.index, "Issue Status"] = payload.Issue_Status
    df.loc[payload.index, "Author"] = payload.Author
    last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    df.loc[payload.index, "Last Updated"] = last_updated
    
    # Save change in the SQLite database
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE diagnostics
            SET Comments = ?, [Issue Status] = ?, Author = ?, [Last Updated] = ?
            WHERE [index] = ?
        """, (payload.Comments, payload.Issue_Status, payload.Author, last_updated, payload.index))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error updating SQLite row: {e}")
        
    return {"status": "success"}

@app.post("/api/reset")
def reset_state():
    global state
    state["dataframe"] = None
    state["status_logs"] = []
    state["is_processing"] = False
    state["processing_complete"] = False
    state["error_message"] = None
    
    # We explicitly keep the SQLite database file (DB_PATH) intact
    # so that new folder selections merge/deduplicate data rather than wiping it.
    return {"status": "reset"}

@app.get("/api/export")
def export_excel():
    global state
    df = state["dataframe"]
    if df is None:
        raise HTTPException(status_code=400, detail="No diagnostic data available to export")
    
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Diagnostic Report')
    
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Diagnostic_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"}
    )
