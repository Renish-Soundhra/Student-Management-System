import streamlit as st
import requests

API_BASE = "http://127.0.0.1:8000"


def get_headers():
    token = st.session_state.get("access_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def api_error(resp):
    try:
        return resp.json().get("detail", "Request failed")
    except Exception:
        return resp.text or "Request failed"


def login(username, password, allowed_roles=None):
    resp = requests.post(f"{API_BASE}/login", json={"username": username, "password": password})
    if resp.status_code == 200:
        data = resp.json()
        role = data["role"]
        if allowed_roles and role not in allowed_roles:
            st.error(f"Please use the {'Admin' if role == 'admin' else 'Student & Teacher'} login panel.")
            return False
        st.session_state["access_token"] = data["access_token"]
        st.session_state["role"] = role
        st.session_state["username"] = data.get("username", username)
        st.session_state["rollno"] = data.get("rollno")
        st.success("Login successful!")
        st.rerun()
        return True
    st.error("Invalid username or password")
    return False


def logout():
    st.session_state.clear()
    st.success("Logged out successfully!")


def show_login_page():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] { display: none; }
        [data-testid="stSidebarCollapsedControl"] { display: none; }
        .block-container { padding-top: 2rem; max-width: 100%; }
        .login-header {
            text-align: center;
            margin-bottom: 1.5rem;
        }
        .login-header h1 {
            font-size: 2rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
        }
        .login-header p {
            color: #64748b;
            margin: 0;
        }
        .portal-card {
            border-radius: 16px;
            padding: 2rem 1.75rem;
            min-height: 420px;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
        }
        .portal-student {
            background: linear-gradient(160deg, #0f766e 0%, #115e59 100%);
            color: white;
        }
        .portal-admin {
            background: linear-gradient(160deg, #1e293b 0%, #0f172a 100%);
            color: white;
        }
        .portal-badge {
            display: inline-block;
            padding: 0.35rem 0.75rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
        }
        .portal-student .portal-badge { background: rgba(255,255,255,0.18); }
        .portal-admin .portal-badge { background: rgba(251, 146, 60, 0.25); color: #fdba74; }
        .portal-title {
            font-size: 1.6rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }
        .portal-desc {
            font-size: 0.95rem;
            opacity: 0.9;
            margin-bottom: 1.5rem;
            line-height: 1.5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="login-header">
            <h1>Student Management System</h1>
            <p>Choose your portal to sign in</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns(2, gap="large")

    with left:
        st.markdown(
            """
            <div class="portal-card portal-student">
                <div class="portal-badge">Student & Teacher</div>
                <div class="portal-title">Campus Portal</div>
                <div class="portal-desc">
                    For students and teachers. Use the username and password provided by your admin.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st_user = st.text_input("Username", key="user_username", placeholder="Enter your username")
        st_pass = st.text_input("Password", type="password", key="user_password", placeholder="Enter your password")
        if st.button("Login as Student / Teacher", type="primary", use_container_width=True, key="user_login"):
            if st_user and st_pass:
                login(st_user, st_pass, allowed_roles=["student", "teacher"])
            else:
                st.warning("Please enter username and password.")

    with right:
        st.markdown(
            """
            <div class="portal-card portal-admin">
                <div class="portal-badge">Administrator</div>
                <div class="portal-title">Admin Portal</div>
                <div class="portal-desc">
                    For administrators only. Manage students, teachers, courses, attendance, and marks.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        admin_user = st.text_input("Admin Email", key="admin_username", placeholder="renishsoundhra@gmail.com")
        admin_pass = st.text_input("Admin Password", type="password", key="admin_password", placeholder="Enter admin password")
        if st.button("Login as Admin", type="primary", use_container_width=True, key="admin_login"):
            if admin_user and admin_pass:
                login(admin_user, admin_pass, allowed_roles=["admin"])
            else:
                st.warning("Please enter admin email and password.")


def show_admin_dashboard():
    st.title("Admin Dashboard")

    menu = st.sidebar.radio(
        "Select Action",
        [
            "View Students",
            "Add Student",
            "Update Student",
            "Delete Student",
            "View Courses",
            "Add Course",
            "Update Course",
            "Delete Course",
            "Manage Users",
            "View Attendance",
            "Update Attendance",
            "Delete Attendance",
            "View Results",
            "Update Result",
            "Delete Result",
        ],
    )

    if menu == "View Students":
        resp = requests.get(f"{API_BASE}/students", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Add Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1, step=1)
        name = st.text_input("Name")
        dept = st.text_input("Department")
        dob = st.date_input("Date of Birth")
        if st.button("Add Student"):
            resp = requests.post(
                f"{API_BASE}/students",
                headers=get_headers(),
                json={"rollno": rollno, "regno": int(regno), "name": name, "dept": dept, "dob": str(dob)},
            )
            if resp.status_code == 200:
                st.success("Student added successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "Update Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1, step=1)
        name = st.text_input("New Name (optional)")
        dept = st.text_input("New Department (optional)")
        dob = st.text_input("New DOB (optional)")
        if st.button("Update"):
            update_data = {"rollno": rollno, "regno": int(regno)}
            if name:
                update_data["name"] = name
            if dept:
                update_data["dept"] = dept
            if dob:
                update_data["dob"] = dob
            resp = requests.put(f"{API_BASE}/students", headers=get_headers(), json=update_data)
            if resp.status_code == 200:
                st.success("Student updated successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "Delete Student":
        rollno = st.text_input("Roll No")
        regno = st.number_input("Reg No", min_value=1, step=1)
        if st.button("Delete"):
            resp = requests.delete(f"{API_BASE}/students/{rollno}/{int(regno)}", headers=get_headers())
            if resp.status_code == 200:
                st.success("Student deleted successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "View Courses":
        resp = requests.get(f"{API_BASE}/courses", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Add Course":
        course_id = st.text_input("Course ID")
        course_name = st.text_input("Course Name")
        name = st.text_input("Instructor Name")
        dept = st.text_input("Department")
        description = st.text_area("Description")
        if st.button("Add Course"):
            resp = requests.post(
                f"{API_BASE}/courses",
                headers=get_headers(),
                json={
                    "course_id": course_id,
                    "course_name": course_name,
                    "name": name,
                    "dept": dept,
                    "description": description,
                },
            )
            if resp.status_code == 200:
                st.success("Course added successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "Update Course":
        course_id = st.text_input("Course ID")
        course_name = st.text_input("New Course Name (optional)")
        name = st.text_input("New Instructor Name (optional)")
        dept = st.text_input("New Department (optional)")
        description = st.text_area("New Description (optional)")
        if st.button("Update Course"):
            update_data = {"course_id": course_id}
            if course_name:
                update_data["course_name"] = course_name
            if name:
                update_data["name"] = name
            if dept:
                update_data["dept"] = dept
            if description:
                update_data["description"] = description
            resp = requests.put(f"{API_BASE}/courses", headers=get_headers(), json=update_data)
            if resp.status_code == 200:
                st.success("Course updated successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "Delete Course":
        course_id = st.text_input("Course ID")
        if st.button("Delete Course"):
            resp = requests.delete(f"{API_BASE}/courses/{course_id}", headers=get_headers())
            if resp.status_code == 200:
                st.success("Course deleted successfully!")
            else:
                st.error(api_error(resp))

    elif menu == "Manage Users":
        st.subheader("Create Teacher or Student Login")
        st.caption("Only the admin can create accounts. Teachers and students cannot register themselves.")

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Role", ["teacher", "student"])
        rollno = st.text_input("Roll No (required for student accounts)", disabled=(role == "teacher"))

        if st.button("Create Account"):
            payload = {"username": username, "password": password, "role": role}
            if role == "student" and rollno:
                payload["rollno"] = rollno
            resp = requests.post(f"{API_BASE}/users", headers=get_headers(), json=payload)
            if resp.status_code == 200:
                st.success(f"{role.capitalize()} account created!")
            else:
                st.error(api_error(resp))

        st.divider()
        st.subheader("Existing Users")
        resp = requests.get(f"{API_BASE}/users", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

        st.divider()
        st.subheader("Reset Password or Delete User")
        target_user = st.text_input("Target Username")
        new_password = st.text_input("New Password (for reset)", type="password")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Reset Password"):
                resp = requests.put(
                    f"{API_BASE}/users/{target_user}/password",
                    headers=get_headers(),
                    json={"password": new_password},
                )
                if resp.status_code == 200:
                    st.success("Password updated!")
                else:
                    st.error(api_error(resp))
        with col2:
            if st.button("Delete User"):
                resp = requests.delete(f"{API_BASE}/users/{target_user}", headers=get_headers())
                if resp.status_code == 200:
                    st.success("User deleted!")
                else:
                    st.error(api_error(resp))

    elif menu == "View Attendance":
        resp = requests.get(f"{API_BASE}/attendance", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Update Attendance":
        rollno = st.text_input("Roll No")
        date = st.date_input("Date")
        status = st.selectbox("Status", ["Present", "Absent"])
        if st.button("Update Attendance"):
            resp = requests.put(
                f"{API_BASE}/attendance",
                headers=get_headers(),
                json={"rollno": rollno, "date": str(date), "status": status},
            )
            if resp.status_code == 200:
                st.success("Attendance updated!")
            else:
                st.error(api_error(resp))

    elif menu == "Delete Attendance":
        rollno = st.text_input("Roll No")
        date = st.date_input("Date")
        if st.button("Delete Attendance"):
            resp = requests.delete(f"{API_BASE}/attendance/{rollno}/{str(date)}", headers=get_headers())
            if resp.status_code == 200:
                st.success("Attendance deleted!")
            else:
                st.error(api_error(resp))

    elif menu == "View Results":
        resp = requests.get(f"{API_BASE}/results", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Update Result":
        rollno = st.text_input("Roll No")
        course_id = st.text_input("Course ID")
        course_name = st.text_input("New Course Name (optional)")
        grade = st.text_input("New Grade (optional)")
        if st.button("Update Result"):
            update_data = {"rollno": rollno, "course_id": course_id}
            if course_name:
                update_data["course_name"] = course_name
            if grade:
                update_data["grade"] = grade
            resp = requests.put(f"{API_BASE}/results", headers=get_headers(), json=update_data)
            if resp.status_code == 200:
                st.success("Result updated!")
            else:
                st.error(api_error(resp))

    elif menu == "Delete Result":
        rollno = st.text_input("Roll No")
        course_id = st.text_input("Course ID")
        if st.button("Delete Result"):
            resp = requests.delete(f"{API_BASE}/results/{rollno}/{course_id}", headers=get_headers())
            if resp.status_code == 200:
                st.success("Result deleted!")
            else:
                st.error(api_error(resp))


def show_teacher_dashboard():
    st.title("Teacher Dashboard")

    menu = st.sidebar.radio(
        "Select Action",
        ["View Students", "View Courses", "View Attendance", "Add Attendance", "View Results", "Upload Marks"],
    )

    if menu == "View Students":
        resp = requests.get(f"{API_BASE}/students", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "View Courses":
        resp = requests.get(f"{API_BASE}/courses", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "View Attendance":
        resp = requests.get(f"{API_BASE}/attendance", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Add Attendance":
        rollno = st.text_input("Roll No")
        date = st.date_input("Date")
        status = st.selectbox("Status", ["Present", "Absent"])
        if st.button("Record Attendance"):
            resp = requests.post(
                f"{API_BASE}/attendance",
                headers=get_headers(),
                json={"rollno": rollno, "date": str(date), "status": status},
            )
            if resp.status_code == 200:
                st.success("Attendance recorded!")
            else:
                st.error(api_error(resp))

    elif menu == "View Results":
        resp = requests.get(f"{API_BASE}/results", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "Upload Marks":
        st.subheader("Upload Student Marks")
        rollno = st.text_input("Roll No")
        course_id = st.text_input("Course ID")
        course_name = st.text_input("Course Name")
        grade = st.text_input("Grade / Marks")
        if st.button("Upload Marks"):
            resp = requests.post(
                f"{API_BASE}/results",
                headers=get_headers(),
                json={"rollno": rollno, "course_id": course_id, "course_name": course_name, "grade": grade},
            )
            if resp.status_code == 200:
                st.success("Marks uploaded successfully!")
            else:
                st.error(api_error(resp))


def show_student_dashboard():
    st.title("Student Dashboard")
    st.caption("View-only access to your records.")

    menu = st.sidebar.radio(
        "Select Action",
        ["My Profile", "View Courses", "View Attendance", "View Marks"],
    )

    if menu == "My Profile":
        resp = requests.get(f"{API_BASE}/students", headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            if data:
                st.dataframe(data, use_container_width=True)
            else:
                st.info("No profile linked to your account yet.")
        else:
            st.error(api_error(resp))

    elif menu == "View Courses":
        resp = requests.get(f"{API_BASE}/courses", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "View Attendance":
        resp = requests.get(f"{API_BASE}/attendance", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))

    elif menu == "View Marks":
        resp = requests.get(f"{API_BASE}/results", headers=get_headers())
        if resp.status_code == 200:
            st.dataframe(resp.json(), use_container_width=True)
        else:
            st.error(api_error(resp))


def main():
    st.set_page_config(page_title="Student Management System", page_icon="🎓", layout="wide")
    st.sidebar.title("Navigation")

    if "access_token" not in st.session_state:
        show_login_page()
    else:
        role = st.session_state.get("role", "student")
        username = st.session_state.get("username", "")
        st.sidebar.write(f"Logged in as: **{username}** ({role.capitalize()})")
        st.sidebar.button("Logout", on_click=logout)

        if role == "admin":
            show_admin_dashboard()
        elif role == "teacher":
            show_teacher_dashboard()
        else:
            show_student_dashboard()


if __name__ == "__main__":
    main()
