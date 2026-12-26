# Smart Complaint Analysis System (CivicPulse AI)

A civic grievance redressal web app where citizens file complaints about local issues (water, drainage, garbage, street lights, roads, traffic signals), and the system automatically assigns each complaint to the right **department** and a **priority level**. Administrators get a dashboard to monitor complaints and mark them as solved.

Built for **Hack Genesis 2026 (Software Track)**. The dataset and locations are based on **Bagalkot, Karnataka**.

---

## Features

**For citizens**
- Register and log in with a User ID and password
- File a complaint with a description, location and an optional photo
- Automatic department routing and priority assignment (High / Medium / Low)
- Unique Complaint ID for tracking (e.g. `A1B2C3D4`)
- View all your complaints, sorted by priority
- Edit a complaint; department and priority are recalculated automatically

**For administrators**
- Separate admin login
- Dashboard with totals: all, pending, solved and high-priority complaints
- Complaints listed with High priority first
- One-click "Mark as Solved"

**Machine learning (included in the repo)**
- Text classifier (TF-IDF + linear SVM) trained on 300 labelled Bagalkot complaints across 6 categories
- Saved as `model.pkl` and `vectorizer.pkl`, ready to plug into the app (see [Using the ML model](#using-the-ml-model))

---

## How it works

```
Citizen submits complaint text + location (+ image)
              |
              v
   Department + priority detection
   (keyword rules in app.py)
              |
              v
   Saved to SQLite (status = Pending)
              |
              v
   Admin dashboard -> Mark as Solved
```

**Priority rules** (`get_priority` in `app.py`)

| Priority | Triggered by keywords |
|---|---|
| High | fire, gas, leak, burst, danger, live wire, short circuit, accident, flood, collapse, emergency, urgent |
| Medium | pothole, damage, overflow, blocked, not working, broken, crack, dirty, smell |
| Low | anything else |

**Department rules** (`get_department` in `app.py`)

| Department | Keywords |
|---|---|
| Water Department | water, pipe, drain |
| Electrical Department | light, electric, power, wire |
| Sanitation Department | garbage, waste, trash, smell |
| Fire Department | fire |
| Roads Department | road, pothole, pavement |
| Horticulture Department | tree, park, garden |
| Public Works Department | everything else |

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| Frontend | HTML templates (Jinja2) |
| ML | scikit-learn (TF-IDF, SVC), pandas, NumPy |
| Other | deep-translator (listed in requirements) |

---

## Project structure

```
.
├── app.py                                   # Flask application
├── requirement.txt                          # Python dependencies
├── complaints.db                            # SQLite DB (created automatically on first run)
├── model.pkl                                # Trained classifier
├── vectorizer.pkl                           # Fitted TF-IDF vectorizer
├── model_train.ipynb                        # Notebook used to train the model
├── complaints_with_bagalkot_locations.csv   # Training dataset
├── templates/
│   ├── index.html
│   ├── register.html
│   ├── complaint.html
│   ├── my_complaints.html
│   ├── edit_complaint.html
│   ├── admin_login.html
│   └── admin_dashboard.html
└── static/
    └── uploads/                             # Uploaded complaint images (created automatically)
```

---

## Getting started

### Prerequisites
- Python 3.9 or later
- pip

### Installation

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd <your-repo-folder>

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirement.txt

# 4. Run the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

The database tables (`users`, `complaints`) and the `static/uploads` folder are created automatically when the app starts.

### Admin access

Open **http://127.0.0.1:5000/admin** and log in with the default demo credentials in `app.py`:

```
Username: admin
Password: 1234
```

Change these before any real deployment.

---

## Routes

| Route | Method | Description |
|---|---|---|
| `/` | GET | Home / citizen login |
| `/register` | GET, POST | Create a citizen account |
| `/login` | POST | Citizen login |
| `/logout` | GET | Citizen logout |
| `/complaint` | GET | Complaint form (login required) |
| `/submit` | POST | Submit a complaint |
| `/my-complaints` | GET | View your complaints |
| `/edit/<complaint_id>` | GET, POST | Edit a complaint |
| `/admin` | GET | Admin login page |
| `/dashboard` | POST | Admin login handler |
| `/admin-dashboard` | GET | Admin dashboard |
| `/solve` | POST | Mark a complaint as solved |
| `/admin-logout` | GET | Admin logout |

---

## Database schema

**users**

| Column | Type |
|---|---|
| userid | TEXT (primary key) |
| password | TEXT |

**complaints**

| Column | Type | Notes |
|---|---|---|
| id | TEXT | 8-character complaint ID |
| userid | TEXT | Who filed it |
| complaint | TEXT | Description |
| location | TEXT | Location entered by the user |
| department | TEXT | Auto-assigned |
| priority | TEXT | High / Medium / Low |
| image | TEXT | Saved image filename (may be empty) |
| status | TEXT | `Pending` or `Solved` |

---

## Machine learning model

| Item | Details |
|---|---|
| Dataset | `complaints_with_bagalkot_locations.csv`: 300 complaints, 3 columns (`Complaint_Text`, `Category`, `Location`) |
| Categories (6, 50 each) | Drainage, Garbage, Traffic Signal, Street Light, Water Supply, Road Damage |
| Preprocessing | Lower-case, remove everything except letters and spaces |
| Features | TF-IDF |
| Model | `SVC(kernel="linear")` |
| Split | 90% train / 10% test (`random_state=42`) |
| Test accuracy | 1.0 on the 30 held-out samples |

The dataset is small and contains repeated sentences (246 unique texts out of 300), so the perfect score is an optimistic baseline rather than a guarantee of real-world accuracy.

### Retraining

Open `model_train.ipynb`, update the CSV path in the first data-loading cell, and run all cells. The last cell writes a new `model.pkl` and `vectorizer.pkl`.

### Using the ML model

`app.py` currently routes with keyword rules. To use the trained classifier instead:

```python
import pickle, re

model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vectorizer.pkl", "rb"))

def predict_category(text):
    clean = re.sub(r"[^a-z ]", "", text.lower())
    return model.predict(vectorizer.transform([clean]))[0]

print(predict_category("Street light not working near the market"))
```

Load the pickles with the same scikit-learn version used for training.

---

## Known limitations and future work

- ML categories (Drainage, Garbage, ...) differ from the department names used in the app, so a mapping is needed to connect them
- Passwords are stored as plain text; hash them (for example with `werkzeug.security`)
- Admin credentials and the Flask secret key are hard-coded; move them to environment variables
- Keyword priority rules can miss context; replace with a trained priority model
- Complaint location is free text; add map or GPS selection
- Add status stages (In Progress), notifications, and multi-language support (Kannada, Hindi)
- Train on a larger, real-world complaint dataset

---

## Author

Vijayalaxmi T Devanagavi
