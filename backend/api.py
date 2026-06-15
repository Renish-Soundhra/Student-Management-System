from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List
import pymongo
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta

app = FastAPI()
app.title = "Student Management API"

mongoclient = pymongo.MongoClient("mongodb://localhost:27017/")
db = mongoclient["studentdb"]
studentscol = db["students"]
coursescol = db["courses"]
attendancecol = db["attendance"]
resultscol = db["results"]
userscol = db["users"]

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


class Student(BaseModel):
    rollno: str
    regno: int
    name: str
    dept: str
    dob: str


class UpdateStudent(BaseModel):
    rollno: str
    regno: int
    name: Optional[str] = None
    dept: Optional[str] = None
    dob: Optional[str] = None


class Course(BaseModel):
    course_id: str
    course_name: str
    name: str
    dept: str
    description: Optional[str] = None


class UpdateCourse(BaseModel):
    course_id: str
    course_name: Optional[str] = None
    name: Optional[str] = None
    dept: Optional[str] = None
    description: Optional[str] = None


class Attendance(BaseModel):
    rollno: str
    date: str
    status: str


class UpdateAttendance(BaseModel):
    rollno: str
    date: str
    status: str


class Result(BaseModel):
    rollno: str
    course_id: str
    course_name: str
    grade: str


class UpdateResult(BaseModel):
    rollno: str
    course_id: str
    course_name: Optional[str] = None
    grade: Optional[str] = None


class CreateUser(BaseModel):
    username: str
    password: str
    role: str
    rollno: Optional[str] = None


class UpdateUserPassword(BaseModel):
    password: str


class LoginUser(BaseModel):
    username: str
    password: str

    class Config:
        extra = "ignore"


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None


class UserResponse(BaseModel):
    username: str
    role: str
    rollno: Optional[str] = None


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(username: str, password: str):
    user = userscol.find_one({"username": username})
    if not user:
        return False
    if not verify_password(password, user["password"]):
        return False
    return {
        "username": user["username"],
        "role": user.get("role", "student"),
        "rollno": user.get("rollno"),
    }


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username, role=payload.get("role"))
    except JWTError:
        raise credentials_exception
    user = userscol.find_one({"username": token_data.username})
    if user is None:
        raise credentials_exception
    return user


def require_admin(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user


def require_teacher(current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["admin", "teacher"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user


def require_student(current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["admin", "teacher", "student"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user


def user_to_response(user: dict) -> dict:
    return {
        "username": user["username"],
        "role": user["role"],
        "rollno": user.get("rollno"),
    }


ADMIN_USERNAME = "renishsoundhra@gmail.com"
ADMIN_PASSWORD = "Reni@2005"


@app.on_event("startup")
def seed_default_admin():
    userscol.update_one(
        {"username": ADMIN_USERNAME},
        {
            "$set": {
                "username": ADMIN_USERNAME,
                "password": get_password_hash(ADMIN_PASSWORD),
                "role": "admin",
            }
        },
        upsert=True,
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/login")
def login(user: LoginUser):
    db_user = authenticate_user(user.username, user.password)
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": db_user["username"], "role": db_user["role"]},
        expires_delta=access_token_expires,
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": db_user["role"],
        "username": db_user["username"],
        "rollno": db_user.get("rollno"),
    }


@app.get("/")
def read_root():
    return {"message": "Welcome to the Student Management API"}


# --- User management (admin only) ---

@app.get("/users", response_model=List[UserResponse], dependencies=[Depends(require_admin)])
def get_users():
    users = list(userscol.find({}, {"_id": 0, "password": 0}))
    return users


@app.post("/users", dependencies=[Depends(require_admin)])
def create_user(user: CreateUser):
    if user.role not in ["teacher", "student"]:
        raise HTTPException(status_code=400, detail="Admin can only create teacher or student accounts")
    if userscol.find_one({"username": user.username}):
        raise HTTPException(status_code=400, detail="Username already exists")
    if user.role == "student" and user.rollno:
        if not studentscol.find_one({"rollno": user.rollno}):
            raise HTTPException(status_code=400, detail="Student record not found for given roll number")
        if userscol.find_one({"rollno": user.rollno}):
            raise HTTPException(status_code=400, detail="A login already exists for this roll number")

    user_dict = {
        "username": user.username,
        "password": get_password_hash(user.password),
        "role": user.role,
    }
    if user.rollno:
        user_dict["rollno"] = user.rollno

    userscol.insert_one(user_dict)
    return {"message": f"{user.role.capitalize()} account created successfully", "user": user_to_response(user_dict)}


@app.put("/users/{username}/password", dependencies=[Depends(require_admin)])
def reset_user_password(username: str, body: UpdateUserPassword):
    if not userscol.find_one({"username": username}):
        raise HTTPException(status_code=404, detail="User not found")
    userscol.update_one({"username": username}, {"$set": {"password": get_password_hash(body.password)}})
    return {"message": "Password updated successfully"}


@app.delete("/users/{username}", dependencies=[Depends(require_admin)])
def delete_user(username: str, current_user: dict = Depends(require_admin)):
    if username == current_user["username"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    result = userscol.delete_one({"username": username})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}


# --- Students ---

@app.get("/students", response_model=List[Student], dependencies=[Depends(require_student)])
def get_students(current_user: dict = Depends(get_current_user)):
    if current_user["role"] == "student" and current_user.get("rollno"):
        student = studentscol.find_one({"rollno": current_user["rollno"]}, {"_id": 0})
        return [student] if student else []
    return list(studentscol.find({}, {"_id": 0}))


@app.post("/students", dependencies=[Depends(require_admin)])
def add_student(student: Student):
    if studentscol.find_one({"rollno": student.rollno, "regno": student.regno}):
        raise HTTPException(status_code=400, detail="Student already exists")
    studentscol.insert_one(student.dict())
    return {"message": "Student added successfully", "student": student}


@app.put("/students", dependencies=[Depends(require_admin)])
def update_student(updated_student: UpdateStudent):
    query = {"rollno": updated_student.rollno, "regno": updated_student.regno}
    if not studentscol.find_one(query):
        raise HTTPException(status_code=404, detail="Student not found")
    update_data = {
        k: v for k, v in updated_student.dict().items()
        if v is not None and k not in ["rollno", "regno"]
    }
    studentscol.update_one(query, {"$set": update_data})
    updated = studentscol.find_one(query, {"_id": 0})
    return {"message": "Student updated successfully", "student": updated}


@app.delete("/students/{rollno}/{regno}", dependencies=[Depends(require_admin)])
def delete_student(rollno: str, regno: int):
    result = studentscol.delete_one({"rollno": rollno, "regno": regno})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student deleted successfully"}


# --- Courses ---

@app.get("/courses", response_model=List[Course], dependencies=[Depends(require_student)])
def get_courses():
    return list(coursescol.find({}, {"_id": 0}))


@app.post("/courses", dependencies=[Depends(require_admin)])
def add_course(course: Course):
    if coursescol.find_one({"course_id": course.course_id}):
        raise HTTPException(status_code=400, detail="Course already exists")
    coursescol.insert_one(course.dict())
    return {"message": "Course added successfully", "course": course}


@app.put("/courses", dependencies=[Depends(require_admin)])
def update_course(updated_course: UpdateCourse):
    query = {"course_id": updated_course.course_id}
    if not coursescol.find_one(query):
        raise HTTPException(status_code=404, detail="Course not found")
    update_data = {
        k: v for k, v in updated_course.dict().items()
        if v is not None and k != "course_id"
    }
    coursescol.update_one(query, {"$set": update_data})
    updated = coursescol.find_one(query, {"_id": 0})
    return {"message": "Course updated successfully", "course": updated}


@app.delete("/courses/{course_id}", dependencies=[Depends(require_admin)])
def delete_course(course_id: str):
    result = coursescol.delete_one({"course_id": course_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted successfully"}


# --- Attendance ---

@app.get("/attendance", response_model=List[Attendance], dependencies=[Depends(require_student)])
def get_attendance(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user["role"] == "student" and current_user.get("rollno"):
        query["rollno"] = current_user["rollno"]
    return list(attendancecol.find(query, {"_id": 0}))


@app.post("/attendance", dependencies=[Depends(require_teacher)])
def add_attendance(record: Attendance):
    attendancecol.insert_one(record.dict())
    return {"message": "Attendance recorded", "attendance": record}


@app.put("/attendance", dependencies=[Depends(require_admin)])
def update_attendance(record: UpdateAttendance):
    query = {"rollno": record.rollno, "date": record.date}
    if not attendancecol.find_one(query):
        raise HTTPException(status_code=404, detail="Attendance record not found")
    attendancecol.update_one(query, {"$set": {"status": record.status}})
    updated = attendancecol.find_one(query, {"_id": 0})
    return {"message": "Attendance updated", "attendance": updated}


@app.delete("/attendance/{rollno}/{date}", dependencies=[Depends(require_admin)])
def delete_attendance(rollno: str, date: str):
    result = attendancecol.delete_one({"rollno": rollno, "date": date})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    return {"message": "Attendance deleted successfully"}


# --- Results / Marks ---

@app.get("/results", response_model=List[Result], dependencies=[Depends(require_student)])
def get_results(current_user: dict = Depends(get_current_user)):
    query = {}
    if current_user["role"] == "student" and current_user.get("rollno"):
        query["rollno"] = current_user["rollno"]
    return list(resultscol.find(query, {"_id": 0}))


@app.post("/results", dependencies=[Depends(require_teacher)])
def add_result(result: Result):
    if resultscol.find_one({"rollno": result.rollno, "course_id": result.course_id}):
        raise HTTPException(status_code=400, detail="Result already exists for this student and course")
    resultscol.insert_one(result.dict())
    return {"message": "Result added", "result": result}


@app.put("/results", dependencies=[Depends(require_admin)])
def update_result(updated: UpdateResult):
    query = {"rollno": updated.rollno, "course_id": updated.course_id}
    if not resultscol.find_one(query):
        raise HTTPException(status_code=404, detail="Result not found")
    update_data = {
        k: v for k, v in updated.dict().items()
        if v is not None and k not in ["rollno", "course_id"]
    }
    resultscol.update_one(query, {"$set": update_data})
    record = resultscol.find_one(query, {"_id": 0})
    return {"message": "Result updated", "result": record}


@app.delete("/results/{rollno}/{course_id}", dependencies=[Depends(require_admin)])
def delete_result(rollno: str, course_id: str):
    result = resultscol.delete_one({"rollno": rollno, "course_id": course_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Result not found")
    return {"message": "Result deleted successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
