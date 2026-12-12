from fastapi import APIRouter, HTTPException, Response, status

from app.dependencies import UserRepositoryDep
from app.repository import DuplicateUserError, UserNotFoundError
from app.schemas import UserCreate, UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserRead], summary="List users")
def list_users(repo: UserRepositoryDep) -> list[UserRead]:
    return repo.list()


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user",
)
def create_user(
    payload: UserCreate,
    response: Response,
    repo: UserRepositoryDep,
) -> UserRead:
    try:
        user = repo.create(payload)
    except DuplicateUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this username or email already exists",
        ) from exc

    response.headers["Location"] = f"/api/v1/users/{user.id}"
    return user


@router.get("/{user_id}", response_model=UserRead, summary="Get a user by id")
def get_user(
    user_id: int,
    repo: UserRepositoryDep,
) -> UserRead:
    user = repo.get(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user",
)
def delete_user(
    user_id: int,
    repo: UserRepositoryDep,
) -> Response:
    try:
        repo.delete(user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
