from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List
import pymongo
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Union

app = FastAPI()
app.title = "Student Management API"

mongoclient = pymongo.MongoClient("mongodb://localhost:27017/")
db = mongoclient["studentdb"]
studentscol = db["students"]
coursescol = db["courses"]
attendancecol = db["attendance"]
resultscol = db["results"]
userscol = db["users"]

# Auth configuration
SECRET_KEY = "your-secret-key"  # In production, use environment variable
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

class Attendance(BaseModel):
    rollno: str
    date: str
    status: str 

class Result(BaseModel):
    rollno: str
    course_id: str
    course_name: str
    grade: str

class RegisterUser(BaseModel):
    username: str
    password: str
    role: str  # admin, teacher, student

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

# Authentication functions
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
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def authenticate_user(username: str, password: str):
    user = userscol.find_one({"username": username})
    if not user:
        return False
    if not verify_password(password, user["password"]):
        return False
    return {
        "username": user["username"],
        "role": user.get("role", "student")  # default to 'student' if missing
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
        role: str = payload.get("role")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username, role=role)
    except JWTError:
        raise credentials_exception
    user = userscol.find_one({"username": token_data.username})
    if user is None:
        raise credentials_exception
    return user

# Role-based dependencies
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/register", response_model=Token)
def register(user: RegisterUser):
    if userscol.find_one({"username": user.username}):
        raise HTTPException(status_code=400, detail="Username already registered")

    hashed_password = get_password_hash(user.password)
    user_dict = user.dict()
    user_dict["password"] = hashed_password

    userscol.insert_one(user_dict)

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role},
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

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
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": db_user["role"]
    }

@app.get("/")
def read_root():
    return {"message": "Welcome to the Student Management API"}

@app.get("/students", response_model=List[Student], dependencies=[Depends(require_student)])
def get_students():
    students = list(studentscol.find({}, {"_id": 0}))
    return students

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
    update_data = {k: v for k, v in updated_student.dict().items() if v is not None and k not in ["rollno", "regno"]}
    studentscol.update_one(query, {"$set": update_data})
    updated = studentscol.find_one(query, {"_id": 0})
    return {"message": "Student updated successfully", "student": updated}

@app.delete("/students/{rollno}/{regno}", dependencies=[Depends(require_admin)])
def delete_student(rollno: str, regno: int):
    result = studentscol.delete_one({"rollno": rollno, "regno": regno})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student deleted successfully"}

@app.get("/courses", response_model=List[Course], dependencies=[Depends(require_student)])
def get_courses():
    courses = list(coursescol.find({}, {"_id": 0}))
    return courses

@app.post("/courses", dependencies=[Depends(require_admin)])
def add_course(course: Course):
    if coursescol.find_one({"course_id": course.course_id}):
        raise HTTPException(status_code=400, detail="Course already exists")
    coursescol.insert_one(course.dict())
    return {"message": "Course added successfully", "course": course}

@app.get("/attendance", response_model=List[Attendance], dependencies=[Depends(require_student)])
def get_attendance():
    attendance = list(attendancecol.find({}, {"_id": 0}))
    return attendance

@app.post("/attendance", dependencies=[Depends(require_teacher)])
def add_attendance(record: Attendance):
    attendancecol.insert_one(record.dict())
    return {"message": "Attendance recorded", "attendance": record}

@app.get("/results", response_model=List[Result], dependencies=[Depends(require_student)])
def get_results():
    results = list(resultscol.find({}, {"_id": 0}))
    return results

@app.post("/results", dependencies=[Depends(require_teacher)])
def add_result(result: Result):
    resultscol.insert_one(result.dict())
    return {"message": "Result added", "result": result}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
