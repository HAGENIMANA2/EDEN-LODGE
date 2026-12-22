# New Eden Lodge - Lodge management app

A simple Kinyarwanda app for New Eden Lodge (Nyamagabe, Rwanda), built with Python and Streamlit.

**What it does**
- Phone-friendly home screen with big buttons, today's summary and a date in Kinyarwanda
- Records each guest: name, room, nights, unit price (FRW) and total price
- Shows daily, weekly and monthly revenue with a chart (owner only)
- Welcome and goodbye messages in Kinyarwanda, sendable through WhatsApp
- Stock (owner only): items by category (cleaning and toiletries, linen and room items, fuel and utilities), stock in/out with the quantity left, and low-stock alerts on the home screen
- Expenses (owner only): salaries, staff meals, stock purchases and unplanned expenses, with a monthly report by category; revenue minus expenses shows as profit
- Daily, weekly and monthly cleaning schedule for rooms and surroundings, with eco-friendly tips
- Owner (admin) login from Secrets; each staff member has their own username and password, created by the owner in the **Abakozi** tab (passwords are stored hashed in the Google Sheet tab "Abakozi"). Staff can record guests and change their own password; only the owner sees revenue, manages staff and deletes entries
- Rooms: 5,000 / 7,000 / 10,000 FRW (change them in `ROOMS` in `app.py`)

## 1. Try it on a computer (demo mode)
```
pip install -r requirements.txt
streamlit run app.py
```
Demo login: username `admin`, password `admin123`. Data is saved in a local file only.

## 2. Save records in Google Sheets (needed for real use)
Streamlit's free hosting erases local files, so records must live in Google Sheets.
1. Create a Google Sheet named "New Eden Lodge". Copy its ID from the address bar (the text between `/d/` and `/edit`).
2. In Google Cloud Console, create a project, enable **Google Sheets API**, create a **Service Account** and download its JSON key.
3. Open your Sheet, click Share, and add the service account's `client_email` as **Editor**.
4. Copy `.streamlit/secrets.toml.example`, fill it in with your owner username and password, Sheet ID and the JSON key values.

The app creates the "Abashyitsi" tab and its headings by itself.

## 3. Put it on GitHub and host it
1. Create an empty GitHub repository.
2. Upload these files (never upload `secrets.toml`; `.gitignore` already blocks it).
3. Go to share.streamlit.io, sign in with GitHub, choose the repository and `app.py`, and click Deploy.
4. In the app's Settings > Secrets, paste the filled-in secrets from step 2.

## 4. Install on an Android phone
Open the app link in Chrome, tap the menu (three dots), then **Add to Home screen**.

## Notes
- Kinyarwanda text was drafted by an AI. Please ask a fluent speaker to check the wording before guests see it.
- Revenue is counted on the date entered for each guest (today by default).

## Using it on an Android phone
1. Open the app link in Chrome.
2. Tap the menu (three dots), then **Add to Home screen** (or **Install app** if Chrome offers it).
3. Open it from the green icon like any other app. Log in with your own username and password.

## Google Sheet tabs created automatically
Abashyitsi (guests), Abakozi (staff accounts), Ibikoresho (stock items), Ingendo_Ububiko (stock in/out), Amafaranga_Yasohotse (expenses).
