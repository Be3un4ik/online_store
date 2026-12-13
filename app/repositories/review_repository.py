
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.review import Review
from app.models.order import Order, OrderItem


class ReviewRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_review(self, review_id: int) -> Review | None:
        return self.db.get(Review, review_id)

    def get_review_for_customer(
        self,
        review_id: int,
        customer_id: int
    ) -> Review | None:
        statement = select(Review).where(
            Review.review_id == review_id,
            Review.customer_id == customer_id
        )
        return self.db.scalar(statement)

    def get_customer_reviews(
        self,
        customer_id: int
    ) -> list[Review]:
        statement = (
            select(Review)
            .where(Review.customer_id == customer_id)
            .options(selectinload(Review.product))
            .order_by(Review.review_date.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_product_reviews(
        self,
        product_id: int
    ) -> list[Review]:
        statement = (
            select(Review)
            .where(Review.product_id == product_id)
            .options(selectinload(Review.customer))
            .order_by(Review.review_date.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_all_reviews(self) -> list[Review]:
        statement = (
            select(Review)
            .options(
                selectinload(Review.customer),
                selectinload(Review.product)
            )
            .order_by(Review.review_date.desc())
        )
        return list(self.db.scalars(statement).all())

    def has_completed_purchase(
        self,
        customer_id: int,
        product_id: int
    ) -> bool:
        statement = (
            select(OrderItem.order_id)
            .join(Order, Order.order_id == OrderItem.order_id)
            .where(
                Order.customer_id == customer_id,
                Order.status == "completed",
                OrderItem.product_id == product_id
            )
            .limit(1)
        )
        return self.db.scalar(statement) is not None

    def create_review(self, review: Review) -> Review:
        self.db.add(review)
        self.db.flush()
        return review
