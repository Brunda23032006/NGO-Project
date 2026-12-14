# ============================================
# NGO RESOURCE MANAGEMENT PLATFORM
# Main Flask Application
# ============================================

from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from mysql.connector import Error

# Initialize Flask App
app = Flask(
    __name__,
    template_folder='../frontend/templates',
    static_folder='../frontend/static'
)
app.secret_key = 'your-secret-key'

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root@123',  # ⚠️ CHANGE THIS TO YOUR MYSQL PASSWORD!
    'database': 'NGO_PLATFORM'
}

# Function to get database connection
def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error: {e}")
        return None

# ============================================
# 1. HOME ROUTE
# ============================================
@app.route('/')
def home():
    """Home Page"""
    return render_template('index.html')

# ============================================
# 2. LOGIN ROUTE
# ============================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """User Login"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Database query
        connection = get_db_connection()
        if connection is None:
            return render_template('login.html', error="Database connection failed")
        
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute('SELECT * FROM LOGIN WHERE EMAIL = %s AND PASSWORD = %s', 
                          (email, password))
            user = cursor.fetchone()
            cursor.close()
            
            if user:
                session['user_id'] = user['LOGIN_ID']
                session['user_type'] = user['USER_TYPE']
                session['email'] = user['EMAIL']
                return redirect(url_for('dashboard'))
            else:
                error = "Invalid credentials!"
                return render_template('login.html', error=error)
        except Error as e:
            print(f"Error: {e}")
            return render_template('login.html', error="Database error")
        finally:
            connection.close()
    
    return render_template('login.html')

# ============================================
# 3. LOGOUT ROUTE
# ============================================
@app.route('/logout')
def logout():
    """User Logout"""
    session.clear()
    return redirect(url_for('home'))

# ============================================
# 4. DASHBOARD ROUTE
# ============================================
@app.route('/dashboard')
def dashboard():
    """Main metrics controller dashboard with absolute count precision"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Failed", 500
        
    try:
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM NGO) AS ngo_count,
                (SELECT COUNT(*) FROM DONOR) AS donor_count,
                (SELECT COUNT(*) FROM DONATION) AS donation_count,
                (SELECT COUNT(*) FROM BENEFICIARY) AS beneficiary_count,
                (SELECT COUNT(*) FROM STAFF) AS staff_count,
                (SELECT COUNT(*) FROM ACTIVITY) AS activity_count
        """)
        
        row = cursor.fetchone()
        cursor.close()
        
        total_ngos = row['ngo_count']
        total_donors = row['donor_count']
        total_donations = row['donation_count']
        total_beneficiaries = row['beneficiary_count']
        total_staff = row['staff_count']
        total_activities = row['activity_count']
        
        return render_template(
            'dashboard.html', 
            total_ngos=total_ngos,
            total_donors=total_donors,
            total_donations=total_donations,
            total_beneficiaries=total_beneficiaries,
            total_staff=total_staff,
            total_activities=total_activities
        )
    except Error as e:
        print(f"Dashboard metrics pinpoint execution load error: {e}")
        return "Internal Metrics Calculation Error", 500
    finally:
        if connection:
            connection.close()

@app.route('/delete_donor/<int:donor_id>', methods=['POST'])
def delete_donor(donor_id):
    """Safely delete a donor record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor(dictionary=True)
        # Fetch LOGIN_ID of donor first
        cursor.execute("SELECT LOGIN_ID FROM DONOR WHERE DONOR_ID = %s", (donor_id,))
        donor_rec = cursor.fetchone()
        login_id = donor_rec['LOGIN_ID'] if donor_rec else None

        # Delete referencing donations due to NOT NULL constraint
        cursor.execute("DELETE FROM DONATION WHERE DONOR_ID = %s", (donor_id,))
        # Delete donor
        cursor.execute("DELETE FROM DONOR WHERE DONOR_ID = %s", (donor_id,))
        # Delete login if exists
        if login_id:
            cursor.execute("DELETE FROM LOGIN WHERE LOGIN_ID = %s", (login_id,))

        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing donor deletion sequence: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('donor'))

@app.route('/delete_ngo/<int:ngo_id>', methods=['POST'])
def delete_ngo(ngo_id):
    """Safely delete an NGO record and all its associated records"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor()
        # 1. Delete activities of this NGO
        cursor.execute("DELETE FROM ACTIVITY WHERE NGO_ID = %s", (ngo_id,))
        # 2. Delete beneficiaries managed by this NGO
        cursor.execute("DELETE FROM BENEFICIARY WHERE NGO_ID = %s", (ngo_id,))
        # 3. Delete donations linked to this NGO
        cursor.execute("DELETE FROM DONATION WHERE NGO_ID = %s", (ngo_id,))
        # 4. Delete resource requests from this NGO
        cursor.execute("DELETE FROM RESOURCE_REQUEST WHERE NGO_ID = %s", (ngo_id,))
        # 5. Delete staff associated with this NGO
        cursor.execute("DELETE FROM STAFF WHERE NGO_ID = %s", (ngo_id,))
        # 6. Delete NGO record itself
        cursor.execute("DELETE FROM NGO WHERE NGO_ID = %s", (ngo_id,))
        
        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing NGO deletion: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('ngo'))

@app.route('/delete_beneficiary/<int:beneficiary_id>', methods=['POST'])
def delete_beneficiary(beneficiary_id):
    """Safely delete a beneficiary record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM BENEFICIARY WHERE BENEFICIARY_ID = %s", (beneficiary_id,))
        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing beneficiary deletion: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('beneficiary'))

@app.route('/delete_staff/<int:staff_id>', methods=['POST'])
def delete_staff(staff_id):
    """Safely delete a staff record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor()
        # Since STAFF_ID is nullable in activity, set it to NULL first
        cursor.execute("UPDATE ACTIVITY SET STAFF_ID = NULL WHERE STAFF_ID = %s", (staff_id,))
        # Delete staff
        cursor.execute("DELETE FROM STAFF WHERE STAFF_ID = %s", (staff_id,))
        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing staff deletion: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('staff'))

@app.route('/delete_donation/<int:donation_id>', methods=['POST'])
def delete_donation(donation_id):
    """Safely delete a donation record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM DONATION WHERE DONATION_ID = %s", (donation_id,))
        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing donation deletion: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('donation'))

@app.route('/delete_activity/<int:activity_id>', methods=['POST'])
def delete_activity(activity_id):
    """Safely delete an activity record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None:
        return "Database Connection Error", 500
        
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM ACTIVITY WHERE ACTIVITY_ID = %s", (activity_id,))
        connection.commit()
        cursor.close()
    except Error as e:
        print(f"Error executing activity deletion: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            
    return redirect(url_for('activity'))

# ============================================
# NGO MANAGEMENT
# ============================================
@app.route('/ngo')
def ngo():

    connection = get_db_connection()

    if connection is None:
        return render_template('ngo.html', ngos=[])

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                NGO_ID,
                NGO_NAME,
                REGISTRATION_NO,
                CONTACT_NO,
                CITY
            FROM NGO
        """)

        ngos = cursor.fetchall()

        cursor.close()

        return render_template('ngo.html', ngos=ngos)

    except Error as e:
        print(f"Error: {e}")
        return render_template('ngo.html', ngos=[])

    finally:
        connection.close()

@app.route('/donor')
def donor():
    connection = get_db_connection()

    if connection is None:
        return render_template('donor.html', donors=[])

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT DONOR_ID,
                   DONOR_NAME,
                   EMAIL,
                   PHONE_NO,
                   CITY,
                   TOTAL_AMOUNT
            FROM DONOR
        """)

        donors = cursor.fetchall()

        cursor.close()

        return render_template('donor.html', donors=donors)

    except Error as e:
        print(f"Error: {e}")
        return render_template('donor.html', donors=[])

    finally:
        connection.close()

@app.route('/donation')
def donation():
    """View all donation records"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None: 
        return render_template('donation.html', donations=[])
        
    try:
        cursor = connection.cursor(dictionary=True)
        # Fetching records without AMOUNT column
        cursor.execute("""
            SELECT d.DONATION_ID, d.DONOR_ID, d.NGO_ID, d.DONATION_TYPE, 
                   d.QUANTITY, d.UNIT, d.DONATION_DATE, d.STATUS, d.DESCRIPTION,
                   dr.DONOR_NAME, n.NGO_NAME 
            FROM DONATION d
            LEFT JOIN DONOR dr ON d.DONOR_ID = dr.DONOR_ID
            LEFT JOIN NGO n ON d.NGO_ID = n.NGO_ID
            ORDER BY d.DONATION_ID ASC
        """)
        donations = cursor.fetchall()
        cursor.close()
        return render_template('donation.html', donations=donations)
    except Error as e:
        print(f"Error fetching donations: {e}")
        return render_template('donation.html', donations=[])
    finally:
        connection.close()

@app.route('/beneficiary')
def beneficiary():
    """View all beneficiaries"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None: 
        return render_template('beneficiary.html', beneficiaries=[])
        
    try:
        cursor = connection.cursor(dictionary=True)
        # Joining with the NGO table so we can show the actual NGO Name instead of just an ID number
        cursor.execute("""
            SELECT b.*, n.NGO_NAME 
            FROM BENEFICIARY b
            LEFT JOIN NGO n ON b.NGO_ID = n.NGO_ID
        """)
        beneficiaries = cursor.fetchall()
        cursor.close()
        return render_template('beneficiary.html', beneficiaries=beneficiaries)
    except Error as e:
        print(f"Error fetching beneficiaries: {e}")
        return render_template('beneficiary.html', beneficiaries=[])
    finally:
        connection.close()

@app.route('/staff')
def staff():
    """View all staff members"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None: 
        return render_template('staff.html', staff_list=[])
        
    try:
        cursor = connection.cursor(dictionary=True)
        # Join with NGO table to pull the managing NGO name
        cursor.execute("""
            SELECT s.*, n.NGO_NAME 
            FROM STAFF s
            LEFT JOIN NGO n ON s.NGO_ID = n.NGO_ID
        """)
        staff_list = cursor.fetchall()
        cursor.close()
        return render_template('staff.html', staff_list=staff_list)
    except Error as e:
        print(f"Error fetching staff: {e}")
        return render_template('staff.html', staff_list=[])
    finally:
        connection.close()

@app.route('/activity')
def activity():
    """View all activity ledger records"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    connection = get_db_connection()
    if connection is None: 
        return render_template('activity.html', activities_list=[])
        
    try:
        cursor = connection.cursor(dictionary=True)
        # Pull text descriptions from STAFF and NGO tables for clean layout presentation
        cursor.execute("""
            SELECT a.*, s.STAFF_NAME, n.NGO_NAME 
            FROM ACTIVITY a
            LEFT JOIN STAFF s ON a.STAFF_ID = s.STAFF_ID
            LEFT JOIN NGO n ON a.NGO_ID = n.NGO_ID
            ORDER BY a.ACTIVITY_ID ASC
        """)
        activities_list = cursor.fetchall()
        cursor.close()
        return render_template('activity.html', activities_list=activities_list)
    except Error as e:
        print(f"Error fetching activity records: {e}")
        return render_template('activity.html', activities_list=[])
    finally:
        connection.close()

@app.route('/add_donor', methods=['GET', 'POST'])
def add_donor():

    if request.method == 'POST':

        donor_name = request.form['donor_name']
        email = request.form['email']
        phone_no = request.form['phone_no']
        city = request.form['city']
        total_amount = request.form['total_amount']

        connection = get_db_connection()

        try:
            cursor = connection.cursor()

            query = """
            INSERT INTO DONOR
            (
                DONOR_NAME,
                EMAIL,
                PHONE_NO,
                CITY,
                TOTAL_AMOUNT
            )
            VALUES
            (%s, %s, %s, %s, %s)
            """

            values = (
                donor_name,
                email,
                phone_no,
                city,
                total_amount
            )

            cursor.execute(query, values)
            connection.commit()

            cursor.close()

            return redirect('/donor')

        except Error as e:
            print(f"Error: {e}")

        finally:
            connection.close()

    return render_template('add_donor.html')
    
@app.route('/add_ngo', methods=['GET', 'POST'])
def add_ngo():

    if request.method == 'POST':

        ngo_name = request.form['ngo_name']
        registration_no = request.form['registration_no']
        contact_no = request.form['contact_no']
        city = request.form['city']

        connection = get_db_connection()

        try:
            cursor = connection.cursor()

            query = """
            INSERT INTO NGO
            (
                NGO_NAME,
                REGISTRATION_NO,
                CONTACT_NO,
                CITY
            )
            VALUES
            (%s,%s,%s,%s)
            """

            values = (
                ngo_name,
                registration_no,
                contact_no,
                city,
            )

            cursor.execute(query, values)
            connection.commit()

            cursor.close()

            return redirect('/ngo')

        except Error as e:
            print(f"Error: {e}")

        finally:
            connection.close()

    return render_template('add_ngo.html')

@app.route('/add_beneficiary', methods=['GET', 'POST'])
def add_beneficiary():
    """Add a new beneficiary record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()
    
    if request.method == 'POST':
        # Grab values from the HTML form 'name' fields
        b_name = request.form['beneficiary_name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone_no']
        address = request.form['address']
        city = request.form['city']
        state = request.form['state']
        need_type = request.form['need_type']
        ngo_id = request.form['ngo_id']
        status = request.form.get('status', 'Active')

        try:
            cursor = connection.cursor()
            query = """
                INSERT INTO BENEFICIARY 
                (BENEFICIARY_NAME, AGE, GENDER, PHONE_NO, ADDRESS, CITY, STATE, NEED_TYPE, NGO_ID, STATUS) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (b_name, age, gender, phone, address, city, state, need_type, ngo_id, status)
            
            cursor.execute(query, values)
            connection.commit()
            cursor.close()
            return redirect(url_for('beneficiary'))
        except Error as e:
            print(f"Error saving beneficiary: {e}")
        finally:
            connection.close()

    # GET Request: Fetch all NGOs so the user can choose which NGO manages this beneficiary via a dropdown
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT NGO_ID, NGO_NAME FROM NGO")
        ngos = cursor.fetchall()
        cursor.close()
        return render_template('add_beneficiary.html', ngos=ngos)
    except Error as e:
        print(f"Error loading NGOs: {e}")
        return render_template('add_beneficiary.html', ngos=[])
    finally:
        if connection:
            connection.close()

@app.route('/add_staff', methods=['GET', 'POST'])
def add_staff():
    """Add a new staff record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()
    
    if request.method == 'POST':
        # Match names with the HTML input form elements
        staff_name = request.form['staff_name']
        position = request.form['position']
        phone_no = request.form['phone_no']
        email = request.form.get('email') or None # Handles null optionals safely
        address = request.form.get('address') or None
        city = request.form.get('city') or None
        state = request.form.get('state') or None
        joining_date = request.form.get('joining_date') or None
        salary = request.form.get('salary') or None
        status = request.form.get('status', 'Active')
        ngo_id = request.form['ngo_id']

        try:
            cursor = connection.cursor()
            query = """
                INSERT INTO STAFF 
                (STAFF_NAME, POSITION, PHONE_NO, EMAIL, ADDRESS, CITY, STATE, JOINING_DATE, SALARY, STATUS, NGO_ID) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (staff_name, position, phone_no, email, address, city, state, joining_date, salary, status, ngo_id)
            
            cursor.execute(query, values)
            connection.commit()
            cursor.close()
            return redirect(url_for('staff'))
        except Error as e:
            print(f"Error saving staff: {e}")
        finally:
            connection.close()

    # GET Request: Populate the managing NGO assignment dropdown selector
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT NGO_ID, NGO_NAME FROM NGO")
        ngos = cursor.fetchall()
        cursor.close()
        return render_template('add_staff.html', ngos=ngos)
    except Error as e:
        print(f"Error loading NGOs: {e}")
        return render_template('add_staff.html', ngos=[])
    finally:
        if connection:
            connection.close()

@app.route('/add_donation', methods=['GET', 'POST'])
def add_donation():
    """Add a new material donation record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()
    
    if request.method == 'POST':
        donor_id = request.form['donor_id']
        ngo_id = request.form['ngo_id']
        donation_type = request.form['donation_type']
        quantity = request.form.get('quantity') or None
        unit = request.form.get('unit') or None
        donation_date = request.form['donation_date']
        status = request.form.get('status', 'Received')
        description = request.form.get('description') or None

        try:
            cursor = connection.cursor()
            # SQL Insert excluding the AMOUNT field
            query = """
                INSERT INTO DONATION 
                (DONOR_ID, NGO_ID, DONATION_TYPE, QUANTITY, UNIT, DONATION_DATE, STATUS, DESCRIPTION) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (donor_id, ngo_id, donation_type, quantity, unit, donation_date, status, description)
            
            cursor.execute(query, values)
            connection.commit()
            cursor.close()
            return redirect(url_for('donation'))
        except Error as e:
            print(f"Error saving donation: {e}")
        finally:
            connection.close()

    # GET Request: Fetch Donors and NGOs for dropdown selectors
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT DONOR_ID, DONOR_NAME FROM DONOR")
        donors = cursor.fetchall()
        
        cursor.execute("SELECT NGO_ID, NGO_NAME FROM NGO")
        ngos = cursor.fetchall()
        cursor.close()
        
        return render_template('add_donation.html', donors=donors, ngos=ngos)
    except Error as e:
        print(f"Error loading dropdown options: {e}")
        return render_template('add_donation.html', donors=[], ngos=[])
    finally:
        if connection:
            connection.close()

@app.route('/add_activity', methods=['GET', 'POST'])
def add_activity():
    """Add a new activity record"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_db_connection()
    
    if request.method == 'POST':
        act_name = request.form['activity_name']
        description = request.form.get('description') or None
        act_date = request.form['activity_date']
        act_time = request.form.get('activity_time') or None
        location = request.form.get('location') or None
        staff_id = request.form.get('staff_id') or None 
        ngo_id = request.form['ngo_id'] 
        b_count = request.form.get('beneficiary_count') or 0
        status = request.form.get('status', 'Planned')

        try:
            cursor = connection.cursor()
            query = """
                INSERT INTO ACTIVITY 
                (ACTIVITY_NAME, DESCRIPTION, ACTIVITY_DATE, ACTIVITY_TIME, LOCATION, STAFF_ID, NGO_ID, BENEFICIARY_COUNT, STATUS) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (act_name, description, act_date, act_time, location, staff_id, ngo_id, b_count, status)
            
            cursor.execute(query, values)
            connection.commit()
            cursor.close()
            return redirect(url_for('activity')) # Redirect back to singular route
        except Error as e:
            print(f"Error saving activity: {e}")
        finally:
            connection.close()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT STAFF_ID, STAFF_NAME FROM STAFF WHERE STATUS = 'Active'")
        staff_members = cursor.fetchall()
        
        cursor.execute("SELECT NGO_ID, NGO_NAME FROM NGO")
        ngos = cursor.fetchall()
        cursor.close()
        return render_template('add_activity.html', staff_members=staff_members, ngos=ngos)
    except Error as e:
        print(f"Error loading dropdown options: {e}")
        return render_template('add_activity.html', staff_members=[], ngos=[])
    finally:
        if connection:
            connection.close()

# ============================================
# 5. RUN FLASK APP
# ============================================
if __name__ == '__main__':
    print("Starting NGO Platform...")
    print("Go to: http://localhost:5000")
    app.run(debug=True, host='localhost', port=5000)