from datetime import datetime

from flask import Blueprint, request, jsonify
from app import db
from app.models import Sales
import csv
import io
from sqlalchemy import func
from app.models import DailySalesSummary
from app.models import ETLJob

import threading  # used for the running the background task

sales_bp = Blueprint("sales", __name__)


@sales_bp.route("/upload-sales", methods=["POST"])
def upload_sales():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]

    if not file.filename.endswith(".csv"):
        return jsonify({"error": "Only CSV files allowed"}), 400

    stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
    reader = csv.DictReader(stream)

    rows_inserted = 0

    sales_objects = []

    for row in reader:
        try:
            sale = Sales(
                date=row["date"], revenue=float(row["revenue"]), region=row["region"]
            )

            sales_objects.append(sale)

        except Exception:
            continue

    db.session.bulk_save_objects(sales_objects)
    db.session.commit()
    rows_inserted = len(sales_objects)

    return (
        jsonify(
            {"message": "File processed successfully", "rows_inserted": rows_inserted}
        ),
        201,
    )


@sales_bp.route("/sales/daily", methods=["GET"])
def get_daily_revenue():
    date = request.args.get("date")

    if not date:
        return jsonify({"error": "Date parameter is required"}), 400

    total_revenue = (
        db.session.query(func.sum(Sales.revenue)).filter(Sales.date == date).scalar()
    )

    if total_revenue is None:
        return jsonify({"message": "No data found for this date"}), 404

    return (
        jsonify(
            {
                "date": date,
                "total_revenue": total_revenue,
            }
        ),
        200,
    )


@sales_bp.route("/sales/monthly", methods=["GET"])
def get_monthly_revenue():
    month = request.args.get("month")  # format: YYYY-MM

    if not month:
        return jsonify({"error": "Month parameter is required"}), 400

    total_revenue = (
        db.session.query(func.sum(Sales.revenue))
        .filter(Sales.date.like(f"{month}%"))
        .scalar()
    )

    if total_revenue is None:
        return jsonify({"message": "No data found for this month"}), 404

    return jsonify({"month": month, "total_revenue": total_revenue}), 200


@sales_bp.route("/sales/by-region", methods=["GET"])
def revenue_by_region():

    results = (
        db.session.query(Sales.region, func.sum(Sales.revenue))
        .group_by(Sales.region)
        .all()
    )

    data = [{"region": region, "total_revenue": total} for region, total in results]

    return jsonify(data), 200


@sales_bp.route("/sales/top-region", methods=["GET"])
def top_region():

    result = (
        db.session.query(Sales.region, func.sum(Sales.revenue).label("total"))
        .group_by(Sales.region)
        .order_by(func.sum(Sales.revenue).desc())
        .first()
    )

    if not result:
        return jsonify({"message": "No data found"}), 404

    return jsonify({"top_region": result[0], "total_revenue": result[1]}), 200


@sales_bp.route("/run-etl", methods=["POST"])
def run_etl():

    job = ETLJob(status="RUNNING", start_time=datetime.utcnow())
    db.session.add(job)
    db.session.commit()

    # Start background thread
    thread = threading.Thread(target=run_etl_process, args=(job.id,))
    thread.start()

    return jsonify({"message": "ETL job started", "job_id": job.id}), 202


def run_etl_process(job_id):

    from app import create_app, db
    from app.models import Sales, DailySalesSummary, ETLJob
    from sqlalchemy import func
    from datetime import datetime

    app = create_app()

    with app.app_context():

        job = ETLJob.query.get(job_id)

        try:
            results = (
                db.session.query(
                    Sales.date, func.sum(Sales.revenue).label("total_revenue")
                )
                .group_by(Sales.date)
                .all()
            )

            rows_processed = 0

            for date, total_revenue in results:

                existing_record = DailySalesSummary.query.filter_by(date=date).first()

                if existing_record:
                    existing_record.total_revenue = total_revenue
                else:
                    summary = DailySalesSummary(date=date, total_revenue=total_revenue)
                    db.session.add(summary)

                rows_processed += 1

            job.status = "SUCCESS"
            job.end_time = datetime.utcnow()
            job.rows_processed = rows_processed

            db.session.commit()

        except Exception as e:
            job.status = "FAILED"
            job.end_time = datetime.utcnow()
            db.session.commit()
            print("ETL ERROR:", e)


@sales_bp.route("/etl-status/<int:job_id>", methods=["GET"])
def get_etl_status(job_id):

    job = ETLJob.query.get(job_id)

    if not job:
        return jsonify({"error": "Job not found"}), 404

    return (
        jsonify(
            {
                "job_id": job.id,
                "status": job.status,
                "start_time": job.start_time,
                "end_time": job.end_time,
                "rows_processed": job.rows_processed,
            }
        ),
        200,
    )
