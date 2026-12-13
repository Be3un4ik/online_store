
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.review import Review
from app.repositories.review_repository import ReviewRepository


class ReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ReviewRepository(db)

    def get_customer_reviews(self, customer_id: int) -> list[Review]:
        return self.repository.get_customer_reviews(customer_id)

    def get_product_reviews(self, product_id: int) -> list[Review]:
        return self.repository.get_product_reviews(product_id)

    def get_all_reviews(self) -> list[Review]:
        return self.repository.get_all_reviews()

    def create_review(
        self,
        customer_id: int,
        product_id: int,
        rating: int,
        comment: str | None
    ) -> Review:
        try:
            if not self.repository.has_completed_purchase(
                customer_id,
                product_id
            ):
                raise ValueError(
                    "Оставить отзыв можно только на приобретённый товар "
                    "из завершённого заказа"
                )

            review = Review(
                customer_id=customer_id,
                product_id=product_id,
                rating=rating,
                comment=comment
            )

            self.repository.create_review(review)
            self.db.commit()
            self.db.refresh(review)

            return review

        except ValueError:
            self.db.rollback()
            raise
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "Вы уже оставили отзыв на этот товар"
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def update_review(
        self,
        review_id: int,
        customer_id: int,
        rating: int | None,
        comment: str | None
    ) -> Review:
        try:
            review = self.repository.get_review_for_customer(
                review_id,
                customer_id
            )

            if review is None:
                raise ValueError("Отзыв не найден")

            if rating is not None:
                review.rating = rating

            if comment is not None:
                review.comment = comment

            self.db.commit()
            self.db.refresh(review)

            return review

        except Exception:
            self.db.rollback()
            raise

    def delete_review(
        self,
        review_id: int,
        customer_id: int
    ) -> None:
        try:
            review = self.repository.get_review_for_customer(
                review_id,
                customer_id
            )

            if review is None:
                raise ValueError("Отзыв не найден")

            self.db.delete(review)
            self.db.commit()

        except Exception:
            self.db.rollback()
            raise
