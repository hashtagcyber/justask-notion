# justask-notion
This project contains a docker container that allows engineers to submit a notion link and have an AI review the document and leave comments about the security of the design.

- it should include a frontend directory that contains a react project. this project allows the user to:
    - submit a notion link
    - view submission history for their user
    - login/logout using descope
    - a settings page that allows them to enter:
        - openai api key
        - notion api key
            - these keys are write-only, the user cannot read their api keys.
        - update the llm prompt that will be used to review the document

- a backend directory that contains a python http server. this server
    - authorizes requests using descope
    - persists user settings in a sqlite database.
        - optionally, we can provide a set of postgres environment variables and connect to a postgres database instead.
        - a history table that contains submitted links and review status
        - a profile table that contains api keys and the prompt used for the review
    - uses mcp an agent loop to read and comment on the document
    - provides a backend for all other frontend features

- A multi stage docker file that first builds the react project, and then hosts it AND the backend apis using the python http server

## Backend Development

1. Copy `.env.example` to `.env` and fill in required values.
2. Install dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
3. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```

The backend will be available at http://localhost:8000