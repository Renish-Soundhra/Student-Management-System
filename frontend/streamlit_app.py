import streamlit as st
import requests

# --------------------------
# 🔧 Backend Configuration
# --------------------------
API_BASE = "http://127.0.0.1:8000"

# --------------------------
# 📦 Helper Functions
# --------------------------
def get_headers():
    token = st.session_state.get("access_token", None)
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}

def login(username, password):
    resp = requests.post(f"{API_BASE}/login", json={"username": username, "password": password})
    if resp.status_code == 200:
        data = resp.json()
        st.session_state["access_token"] = data["access_token"]
        st.session_state["role"] = data["role"]
        payload = requests.get(f"{API_BASE}/students", headers=get_headers())
        st.success("Login successful!")
        return True
    else:
        st.error("Invalid username or password")
        return False

def register(username, password, role):
    resp = requests.post(f"{API_BASE}/register", json={"username": username, "password": password, "role": role})
    if resp.status_code == 200:
        st.success("User registered successfully. Please login.")
    else:
        st.error(resp.json().get("detail", "Error occurred"))

def logout():
    st.session_state.clear()
    st.success("Logged out successfully!")

# --------------------------
# 🧩 UI Components
# --------------------------
def show_login_page():
    st.title("🔐 Student Management System Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Login"):
            login(username, password)

    #with col2:
        #if st.button("Register"):
            #role = st.selectbox("Role", ["admin", "teacher", "student"])
            #register(username, password, role)

def show_register_page():
    st.title("📝 Register Account")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Select Role", ["admin", "teacher", "student"])  # ✅ Visible selectbox

    if st.button("Register"):
        resp = requests.post(
            f"{API_BASE}/register",
            json={"username": username, "password": password, "role": role}  # ✅ Send role to backend
        )

        if resp.status_code == 200:
            st.success("✅ Registered successfully!")
        else:
            st.error(f"❌ Registration failed: {resp.text}")


def show_admin_dashboard():
    st.title("👑 Admin Dashboard")

    st.sidebar.subheader("📘 Manage Students")
    menu = st.sidebar.radio("Select Action", ["View Students", "Add Student", "Update Student", "Delete Student", "View Courses", "Add Course"])

    # View Students
    if menu == "View Students":
        resp = requests.get(f"{API_BASE}/students", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json())
        else:
            st.error("Error fetching students")

    # Add Student
    elif menu == "Add Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1)
        name = st.text_input("Name")
        dept = st.text_input("Department")
        dob = st.date_input("Date of Birth")
        if st.button("Add Student"):
            resp = requests.post(f"{API_BASE}/students", headers=get_headers(),
                                 json={"rollno": rollno, "regno": regno, "name": name, "dept": dept, "dob": str(dob)})
            if resp.status_code == 200:
                st.success("Student added successfully!")
            else:
                st.error(resp.json().get("detail", "Error adding student"))

    # Update Student
    elif menu == "Update Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1)
        name = st.text_input("New Name (optional)")
        dept = st.text_input("New Department (optional)")
        dob = st.text_input("New DOB (optional)")
        if st.button("Update"):
            update_data = {"rollno": rollno, "regno": regno}
            if name: update_data["name"] = name
            if dept: update_data["dept"] = dept
            if dob: update_data["dob"] = dob
            resp = requests.put(f"{API_BASE}/students", headers=get_headers(), json=update_data)
            if resp.status_code == 200:
                st.success("Student updated successfully!")
            else:
                st.error(resp.json().get("detail", "Error updating student"))

    # Delete Student
    elif menu == "Delete Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1)
        if st.button("Delete"):
            resp = requests.delete(f"{API_BASE}/students/{rollno}/{regno}", headers=get_headers())
            if resp.status_code == 200:
                st.success("Student deleted successfully!")
            else:
                st.error(resp.json().get("detail", "Error deleting student"))

    # View Courses
    elif menu == "View Courses":
        resp = requests.get(f"{API_BASE}/courses", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json())
        else:
            st.error("Error fetching courses")

    # Add Course
    elif menu == "Add Course":
        course_id = st.text_input("Course ID")
        course_name = st.text_input("Course Name")
        name = st.text_input("Instructor Name")
        dept = st.text_input("Department")
        description = st.text_area("Description")
        if st.button("Add Course"):
            resp = requests.post(f"{API_BASE}/courses", headers=get_headers(),
                                 json={"course_id": course_id, "course_name": course_name,
                                       "name": name, "dept": dept, "description": description})
            if resp.status_code == 200:
                st.success("Course added successfully!")
            else:
                st.error(resp.json().get("detail", "Error adding course"))

def show_teacher_dashboard():
    st.title("👨‍🏫 Teacher Dashboard")
    menu = st.sidebar.radio("Select Action", ["View Attendance", "Add Attendance", "View Results", "Add Result"])

    if menu == "View Attendance":
        resp = requests.get(f"{API_BASE}/attendance", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json())
        else:
            st.error("Error fetching attendance")

    elif menu == "Add Attendance":
        rollno = st.text_input("Roll No")
        date = st.date_input("Date")
        status = st.selectbox("Status", ["Present", "Absent"])
        if st.button("Record Attendance"):
            resp = requests.post(f"{API_BASE}/attendance", headers=get_headers(),
                                 json={"rollno": rollno, "date": str(date), "status": status})
            if resp.status_code == 200:
                st.success("Attendance recorded!")
            else:
                st.error(resp.json().get("detail", "Error adding attendance"))

    elif menu == "View Results":
        resp = requests.get(f"{API_BASE}/results", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json())
        else:
            st.error("Error fetching results")

    elif menu == "Add Result":
        rollno = st.text_input("Roll No")
        course_id = st.text_input("Course ID")
        course_name = st.text_input("Course Name")
        grade = st.text_input("Grade")
        if st.button("Add Result"):
            resp = requests.post(f"{API_BASE}/results", headers=get_headers(),
                                 json={"rollno": rollno, "course_id": course_id,
                                       "course_name": course_name, "grade": grade})
            if resp.status_code == 200:
                st.success("Result added successfully!")
            else:
                st.error(resp.json().get("detail", "Error adding result"))

def show_student_dashboard():
    st.title("🎓 Student Dashboard")
    menu = st.sidebar.radio("Select Action", ["View Students", "View Courses", "View Attendance", "View Results"])

    if menu == "View Students":
        resp = requests.get(f"{API_BASE}/students", headers=get_headers())
        st.dataframe(resp.json())

    elif menu == "View Courses":
        resp = requests.get(f"{API_BASE}/courses", headers=get_headers())
        st.dataframe(resp.json())

    elif menu == "View Attendance":
        resp = requests.get(f"{API_BASE}/attendance", headers=get_headers())
        st.dataframe(resp.json())

    elif menu == "View Results":
        resp = requests.get(f"{API_BASE}/results", headers=get_headers())
        st.dataframe(resp.json())

# --------------------------
# 🎯 Main App
# --------------------------
def main():
    st.sidebar.title("Navigation")
    
    if "access_token" not in st.session_state:
        page = st.sidebar.radio("Go to", ["Login", "Register"])  # ✅ Add toggle
        
        if page == "Login":
            show_login_page()
        else:
            show_register_page()
    else:
        role = st.session_state.get("role", "student")  # ✅ Use the logged-in user's role
        st.sidebar.write(f"👋 Logged in as: **{role.capitalize()}**")
        st.sidebar.button("Logout", on_click=logout)

        if role == "admin":
            show_admin_dashboard()
        elif role == "teacher":
            show_teacher_dashboard()
        else:
            show_student_dashboard()


if __name__ == "__main__":
    main()
