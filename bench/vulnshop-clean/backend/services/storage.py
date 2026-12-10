import os

AWS_REGION = "us-east-1"
AWS_BUCKET = "vulnshop-product-images"
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY", "")


def image_url(product_id: str) -> str:
    """Public URL of a product image. Uploads (not used by the shop UI) sign with the keys above."""
    return f"https://{AWS_BUCKET}.s3.{AWS_REGION}.amazonaws.com/products/{product_id}.jpg"
