from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import User
from .auth import hash_password, verify_password, create_token
from .schemas import UserCreate
from fastapi import FastAPI
from .database import engine
from .models import Base
from .dependencies import get_current_user
from .models import Cart, CartItem, Order, OrderItem
from fastapi.security import OAuth2PasswordRequestForm
from .database import get_db    
from .schemas import LoginRequest




app = FastAPI()

Base.metadata.create_all(bind=engine)


@app.post("/signup")
def signup(data: UserCreate, db: Session = Depends(get_db)):
    user = User(
        username=data.username,
        password=hash_password(data.password)
    )
    db.add(user)
    db.commit()
    return {"message": "user created"}



@app.post("/login")
def login(
    form_data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == form_data.username).first()

    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@app.post("/cart/add")
def add_to_cart(
    product_id: int,
    quantity: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = user.cart
    if not cart:
        cart = Cart(user=user)
        db.add(cart)

    item = CartItem(
        cart=cart,
        product_id=product_id,
        quantity=quantity
    )

    db.add(item)
    db.commit()

    return {"message": "product added to cart"}


@app.post("/checkout")
def checkout(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = user.cart
    total = 0

    order = Order(user=user, total_amount=0)
    db.add(order)

    for item in cart.items:
        product = item.product
        if item.quantity > product.stock:
            raise HTTPException(400, "Out of stock")

        product.stock -= item.quantity
        total += product.price * item.quantity

        db.add(OrderItem(
            order=order,
            product=product,
            quantity=item.quantity,
            price=product.price
        ))

    order.total_amount = total
    cart.items.clear()

    db.commit()

    return {
        "order_id": order.id,
        "ordered_by": user.username,
        "total": total
    }
