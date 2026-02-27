from app import db


class Sales(db.Model):
    __tablename__ = "sales"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20), nullable=False)
    revenue = db.Column(db.Float, nullable=False)
    region = db.Column(db.String(50), nullable=False)


class DailySalesSummary(db.Model):
    __tablename__ = "daily_sales_summary"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20), nullable=False, unique=True)
    total_revenue = db.Column(db.Float, nullable=False)


class ETLJob(db.Model):
    __tablename__ = "etl_jobs"

    id = db.Column(db.Integer, primary_key=True)
    status = db.Column(db.String(20), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    rows_processed = db.Column(db.Integer, nullable=True)
