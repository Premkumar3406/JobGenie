# JobGenie

JobGenie is a Django API with a Streamlit dashboard. The AI Assistant is an
initial, lightweight intent-classification and retrieval implementation.

## AI Assistant architecture

- The assistant uses the signed-in Django session and the existing
  `delivery.Customer` role convention (`admin` is the administrator).
- A small intent classifier routes requests to fixed, permission-checked
  Django ORM queries. It never generates SQL, runs Python from a prompt, or
  changes job/application records.
- Job search ranks active database listings against words in the question and
  recent conversation. This is lexical retrieval, not embedding/vector search.
- Answers are composed from live database results. Application records are
  filtered by the authenticated customer; admin answers contain aggregates and
  job listing fields, not applicant contact details.
- Chat history is stored in the database and scoped to its owning customer.
- The current implementation is **not an SLM and does not use generative AI**.
  At implementation time, the available Python 3.12 environment had 8 GB RAM,
  integrated graphics, and no PyTorch or Transformers installation. This
  retrieval baseline avoids imposing a large model/runtime download. It can
  later be extended behind `ai_assistant.services.generate_answer` with a
  locally hosted, instruction-tuned model such as Qwen2.5-1.5B-Instruct, while
  retaining the allow-listed database retrieval and authorization checks.

## Install and run

From the repository parent directory on Windows:

```powershell
.\myenv\Scripts\Activate.ps1
python -m pip install -r .\jobgenie\jobgenie\requirements.txt
cd .\jobgenie
python manage.py migrate
python manage.py runserver
```

In a second terminal, from the repository parent:

```powershell
.\myenv\Scripts\Activate.ps1
cd .\jobgenie
streamlit run .\jobgenie\landingpage.py
```

The chatbot works without downloading a model; this baseline has no model
weights to download. The frontend defaults to the Django API at
`http://127.0.0.1:8000`. Set `JOBGENIE_API_URL` if the API runs elsewhere.
No Hugging Face model is loaded or required.

## Deploy

The Streamlit frontend and Django API are separate services in production.
Deploy the included `render.yaml` as a Render Blueprint to create both services.
When prompted, set `JOBGENIE_INITIAL_ADMIN_PASSWORD` to a password with at
least 12 characters. Render configures the API host for the frontend when both
services are deployed from this Blueprint.

If the frontend is hosted on Streamlit Community Cloud instead, deploy the
Django API separately (for example, with the `jobgenie-api` service in
`render.yaml`), then add the API's public HTTPS URL to the Streamlit app's
**Settings → Secrets**:

```toml
JOBGENIE_API_URL = "https://your-jobgenie-api-host"
```

Use the API service's actual public hostname, without a trailing slash. The
frontend cannot use `127.0.0.1` or `localhost` to reach a separately hosted API.
To check the API deployment, open `https://your-jobgenie-api-host/api/csrf/`;
a healthy service returns JSON containing a CSRF token.

## Application resumes

Job seekers must upload a PDF or DOCX resume (maximum 10 MB) when applying.
Files are stored under `media/resumes/` and are available from My Applications
and Candidate Profiles through authenticated downloads. Apply the database
migration with `python manage.py migrate` before running the updated app.

## Chatbot API

All endpoints require the existing authenticated Django session. Mutating
requests must include the same CSRF token as the rest of the application.

- `POST /api/chatbot/message/` — JSON body: `{"message": "Show Python jobs"}`
  and optionally `conversation_id`; returns the answer, detected intent,
  conversation id, and server-identified role.
- `GET /api/chatbot/history/` — returns the current user's most recent
  conversation. An optional `conversation_id` must belong to that user.
- `DELETE /api/chatbot/history/` — clears only the authenticated user's
  chatbot conversations.

The Streamlit assistant is embedded in both the Admin and Job Seeker dashboards.
The backend determines the user's role; there is no role selector in the UI.
