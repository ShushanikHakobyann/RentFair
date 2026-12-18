# RentFair Yerevan — Project S5 prototype

A full-stack prototype for rental-price estimation in Yerevan, Armenia.

## Features
- Responsive website with a rental fair-price calculator
- FastAPI REST backend
- Pandas-based dataset analysis
- Scikit-learn Random Forest regression model
- District-level rental statistics
- Price deviation and simple statistical review indicators
- Interactive API documentation at `/docs`

## Important data note
`data/rental_listings_demo.csv` contains **synthetic demonstration data** generated for software testing. It is not scraped from real listings and must not be presented as actual Yerevan market data. Replace it with a properly sourced, licensed and cleaned dataset before making real-market claims.

## Run locally (Windows PowerShell)

1. Install Python 3.10 or newer.
2. Extract this project folder.
3. Open PowerShell in the `RentFair_Yerevan` folder.
4. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
pip install -r requirements.txt
```

6. Start the website:

```powershell
uvicorn main:app --reload
```

7. Open:
- Website: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

## API example

`POST /api/estimate`

```json
{
  "district": "Kentron",
  "rooms": 2,
  "area_sqm": 65,
  "advertised_rent_amd": 450000
}
```

## Replacing the dataset
Keep the CSV columns:
- `listing_id`
- `district`
- `rooms`
- `area_sqm`
- `monthly_rent_amd`
- `latitude`
- `longitude`
- `source`

Use verified listings, document collection dates and sources, remove duplicates, normalize currency and area units, and respect the source websites' terms and applicable data-protection requirements.

## Current limitations / next steps
- The demo model uses only district, room count and area. Add distance to metro, universities and city-centre features when reliable geographic data is available.
- The current anomaly indicators are statistical flags, not fraud detection or proof of fraud.
- Add validation, model evaluation by district, data freshness tracking and tests before production use.
- Accessibility should be audited against WCAG 2.2 AA / applicable ADA requirements; this prototype is not yet certified accessible.
