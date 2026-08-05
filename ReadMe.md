Here’s a clean, structured set of run instructions for all your projects from **Phase 1 to Phase 9**:

---

## 🛠️ General Run Instructions (Phase 1–7)
For each phase (1 through 7), follow these steps:

1. **Navigate to the project folder**  
   ```bash
   cd phaseX   # replace X with the phase number
   ```

2. **Install dependencies**  
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Streamlit app**  
   ```bash
   streamlit run app.py
   ```

---

## 🐳 Docker-Based Run Instructions (Phase 8–9)
For **Phase 8** and **Phase 9**, you need Docker Compose in addition to the above steps.

1. **Navigate to the project folder**  
   ```bash
   cd phase8   # or phase9
   ```

2. **Install dependencies (optional if Docker handles it)**  
   ```bash
   pip install -r requirements.txt
   ```

3. **Run using Docker Compose**  
   ```bash
   docker compose up --build
   ```

   - This will build the image and start the containerized Streamlit app.  
   - Access the app at:  
     ```
     http://localhost:8501
     ```

---

## 📋 Summary Table

| Phase   | Steps                                                                 |
|---------|----------------------------------------------------------------------|
| 1–7     | `pip install -r requirements.txt` → `streamlit run app.py`           |
| 8–9     | `pip install -r requirements.txt` → `docker compose up --build`      |

---