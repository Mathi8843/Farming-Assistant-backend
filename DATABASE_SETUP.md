# Database Setup Instructions

## Option 1: Using Python Script (Recommended)

This is the easiest way - SQLAlchemy will create all tables automatically.

1. Make sure you're in the backend directory:
```bash
cd backend
```

2. Activate virtual environment (if not already activated):
```bash
venv\Scripts\activate  # Windows
```

3. Run the initialization script:
```bash
python init_db.py
```

You should see:
```
Creating database tables...
✅ All tables created successfully!

Created tables:
  - users
  - farmer_profiles
  - crop_recommendations
  - disease_detections
```

## Option 2: Using SQL Script (Manual)

If you prefer to create tables manually using MySQL Workbench or command line:

1. Open MySQL command line or MySQL Workbench

2. Run the SQL script:
```bash
mysql -u root -p agridb < schema.sql
```

Or in MySQL Workbench:
- Open `schema.sql`
- Execute the script

## Verify Tables Created

### Using MySQL Command Line:
```bash
mysql -u root -p
```

Then:
```sql
USE agridb;
SHOW TABLES;
DESCRIBE users;
```

### Using Python:
```bash
python -c "from database import engine; print(engine.table_names())"
```

## Tables Created

1. **users**
   - id (Primary Key)
   - username (Unique)
   - email (Unique, Optional)
   - password_hash
   - created_at, updated_at

2. **farmer_profiles**
   - id (Primary Key)
   - user_id (Foreign Key → users.id)
   - farmer_id (Unique)
   - name, location, soil_type, farm_size
   - crops (JSON string)
   - created_at, updated_at

3. **crop_recommendations**
   - id (Primary Key)
   - farmer_id (Foreign Key → farmer_profiles.farmer_id)
   - season
   - recommended_crops (JSON)
   - confidence_scores (JSON)
   - explanation (SHAP output)
   - created_at

4. **disease_detections**
   - id (Primary Key)
   - farmer_id (Foreign Key → farmer_profiles.farmer_id)
   - image_path
   - detected_disease
   - confidence
   - explanation (LIME output)
   - recommendations
   - created_at

## Troubleshooting

**Error: "Access denied for user"**
- Check your MySQL credentials in `database.py`
- Make sure MySQL server is running

**Error: "Unknown database 'agridb'"**
- Create the database first:
  ```sql
  CREATE DATABASE agridb;
  ```

**Error: "Table already exists"**
- Tables are already created, you're good to go!
- To recreate: Drop tables first (⚠️ This deletes all data):
  ```sql
  DROP TABLE IF EXISTS disease_detections;
  DROP TABLE IF EXISTS crop_recommendations;
  DROP TABLE IF EXISTS farmer_profiles;
  DROP TABLE IF EXISTS users;
  ```

## Next Steps

Once tables are created, your backend is ready! Test it:

1. Visit: http://localhost:8000/docs
2. Try the `/auth/signup` endpoint
3. Try the `/auth/login` endpoint
