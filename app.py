import math
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, render_template, request, jsonify, session,redirect,url_for,Response,flash
import os
import mysql.connector
from mysql.connector import Error
import json
import io
import numpy as np
from enum import Enum
import warnings
import threading
import utils
import random
import time
import cv2
import keyboard

#variables
studentInfo=None
camera=None
profileName=None

#Flask's Application Configuration
warnings.filterwarnings("ignore")
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'xyz'

#Database Configuration
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='12012003',
            database='examproctordb'
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

executor = ThreadPoolExecutor(max_workers=4)  # Adjust the number of workers as needed

#Function to show face detection's Rectangle in Face Input Page
def capture_by_frames():
    global camera
    utils.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    while True:
        success, frame = utils.cap.read()  # read the camera frame
        detector=cv2.CascadeClassifier('Haarcascades/haarcascade_frontalface_default.xml')
        faces=detector.detectMultiScale(frame,1.2,6)
         #Draw the rectangle around each face
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 3)
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

#Function to start Cheat Detection when exam begins
def start_cheat_detection():
    """Khởi chạy các chức năng phát hiện gian lận khi bắt đầu thi"""
    global executor
    print("🚀 Khởi chạy chức năng phát hiện gian lận...")
    
    # Khởi tạo camera nếu chưa có
    if utils.cap is None:
        utils.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not utils.cap.isOpened():
            print("❌ Không thể mở camera!")
            return False
    
    # Set Globalflag = True để kích hoạt phát hiện gian lận
    utils.Globalflag = True
    print(f"✅ Globalflag = {utils.Globalflag}")
    
    # Khởi chạy các chức năng phát hiện gian lận
    task1 = executor.submit(utils.cheat_Detection2)  # MTOP + Screen Detection
    task2 = executor.submit(utils.cheat_Detection1)  # Head Movement Detection  
    task3 = executor.submit(utils.fr.run_recognition)  # Face Recognition
    task4 = executor.submit(utils.a.record)  # Voice Detection
    
    print("✅ Tất cả chức năng phát hiện gian lận đã được khởi chạy")
    return True


#Login Related
@app.route('/')
def main():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    global studentInfo
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        connection = get_db_connection()
        if connection is None:
            flash('Database connection error', category='error')
            return redirect(url_for('main'))
            
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT * FROM students WHERE Email=%s AND Password=%s", (username, password))
            data = cursor.fetchone()
            
            if data is None:
                flash('Your Email or Password is incorrect, try again.', category='error')
                return redirect(url_for('main'))
            else:
                id, name, email, password, role = data
                studentInfo = {"Id": id, "Name": name, "Email": email, "Password": password}
                if role == 'STUDENT':
                    utils.Student_Name = name
                    return redirect(url_for('rules'))
                else:
                    return redirect(url_for('adminStudents'))
        except Error as e:
            flash(f'Database error: {e}', category='error')
            return redirect(url_for('main'))
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

@app.route('/logout')
def logout():
    return render_template('login.html')

#Student Related
@app.route('/rules')
def rules():
    return render_template('ExamRules.html')

@app.route('/faceInput')
def faceInput():
    return render_template('ExamFaceInput.html')

@app.route('/video_capture')
def video_capture():
    return Response(capture_by_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/saveFaceInput')
def saveFaceInput():
    global profileName
    if utils.cap.isOpened():
        utils.cap.release()
    cam = cv2.VideoCapture(0)
    success, frame = cam.read()  # read the camera frame
    profileName=f"{studentInfo['Name']}_{utils.get_resultId():03}" + "Profile.jpg"
    cv2.imwrite(profileName,frame)
    utils.move_file_to_output_folder(profileName,'Profiles')
    cam.release()
    return redirect(url_for('confirmFaceInput'))

@app.route('/confirmFaceInput')
def confirmFaceInput():
    profile = profileName
    utils.fr.encode_faces()
    return render_template('ExamConfirmFaceInput.html', profile = profile)

@app.route('/systemCheck')
def systemCheck():
    return render_template('ExamSystemCheck.html')

@app.route('/systemCheck', methods=["POST"])
def systemCheckRoute():
    if request.method == 'POST':
        examData = request.json
        output = 'exam'
        if 'Not available' in examData['input'].split(';'): output = 'systemCheckError'
    return jsonify({"output": output})

@app.route('/systemCheckError')
def systemCheckError():
    return render_template('ExamSystemCheckError.html')

@app.route('/exam')
def exam():
    utils.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    keyboard.hook(utils.shortcut_handler)
    return render_template('Exam.html')

@app.route('/exam', methods=["POST"])
def examAction():
    link = ''
    if request.method == 'POST':
        examData = request.json
        if(examData['input']!=''):
            utils.Globalflag= False
            utils.cap.release()
            utils.write_json({
                "Name": ('Prohibited Shorcuts (' + ','.join(list(dict.fromkeys(utils.shorcuts))) + ') are detected.'),
                "Time": (str(len(utils.shorcuts)) + " Counts"),
                "Duration": '',
                "Mark": (1.5 * len(utils.shorcuts)),
                "Link": '',
                "RId": utils.get_resultId()
            })
            utils.shorcuts=[]
            trustScore= utils.get_TrustScore(utils.get_resultId())
            totalMark=  math.floor(float(examData['input'])* 6.6667)
            if trustScore >=30:
                status="Fail(Cheating)"
                link = 'showResultFail'
            else:
                if totalMark < 50:
                    status="Fail"
                    link = 'showResultFail'
                else:
                    status="Pass"
                    link = 'showResultPass'
            utils.write_json({
                "Id": utils.get_resultId(),
                "Name": studentInfo['Name'],
                "TotalMark": totalMark,
                "TrustScore": max(100-trustScore, 0),
                "Status": status,
                "Date": time.strftime("%Y-%m-%d", time.localtime(time.time())),
                "StId": studentInfo['Id'],
                "Link" : profileName
            },"result.json")
            resultStatus= studentInfo['Name']+';'+str(totalMark)+';'+status+';'+time.strftime("%Y-%m-%d", time.localtime(time.time()))
        else:
            start_cheat_detection()
            utils.Globalflag = True
            print('🚀 Đã kích hoạt chức năng phát hiện gian lận')
            resultStatus=''
    return jsonify({"output": resultStatus, "link": link})

@app.route('/showResultPass/<result_status>')
def showResultPass(result_status):
    return render_template('ExamResultPass.html',result_status=result_status)

@app.route('/showResultFail/<result_status>')
def showResultFail(result_status):
    return render_template('ExamResultFail.html',result_status=result_status)

#Admin Related
@app.route('/adminResults')
def adminResults():
    results = utils.getResults()
    return render_template('Results.html', results=results)

@app.route('/adminResultDetails/<resultId>')
def adminResultDetails(resultId):
    result_Details = utils.getResultDetails(resultId)
    return render_template('ResultDetails.html', resultDetials=result_Details)

@app.route('/adminResultDetailsVideo/<videoInfo>')
def adminResultDetailsVideo(videoInfo):
    return render_template('ResultDetailsVideo.html', videoInfo= videoInfo)

@app.route('/adminStudents')
def adminStudents():
    connection = get_db_connection()
    if connection is None:
        flash('Database connection error', category='error')
        return redirect(url_for('main'))
        
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM students where Role='STUDENT'")
        data = cursor.fetchall()
        return render_template('Students.html', students=data)
    except Error as e:
        flash(f'Database error: {e}', category='error')
        return redirect(url_for('main'))
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

@app.route('/insertStudent', methods=['POST'])
def insertStudent():
    if request.method == "POST":
        name = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        connection = get_db_connection()
        if connection is None:
            flash('Database connection error', category='error')
            return redirect(url_for('adminStudents'))
            
        try:
            cursor = connection.cursor()
            cursor.execute("INSERT INTO students (Name, Email, Password, Role) VALUES (%s, %s, %s, %s)", 
                         (name, email, password, 'STUDENT'))
            connection.commit()
            return redirect(url_for('adminStudents'))
        except Error as e:
            flash(f'Database error: {e}', category='error')
            return redirect(url_for('adminStudents'))
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

@app.route('/deleteStudent/<string:stdId>', methods=['GET'])
def deleteStudent(stdId):
    connection = get_db_connection()
    if connection is None:
        flash('Database connection error', category='error')
        return redirect(url_for('adminStudents'))
        
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM students WHERE ID=%s", (stdId,))
        connection.commit()
        flash("Record Has Been Deleted Successfully")
        return redirect(url_for('adminStudents'))
    except Error as e:
        flash(f'Database error: {e}', category='error')
        return redirect(url_for('adminStudents'))
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

@app.route('/updateStudent', methods=['POST', 'GET'])
def updateStudent():
    if request.method == 'POST':
        id_data = request.form['id']
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        connection = get_db_connection()
        if connection is None:
            flash('Database connection error', category='error')
            return redirect(url_for('adminStudents'))
            
        try:
            cursor = connection.cursor()
            cursor.execute("""
                   UPDATE students
                   SET Name=%s, Email=%s, Password=%s
                   WHERE ID=%s
                """, (name, email, password, id_data))
            connection.commit()
            return redirect(url_for('adminStudents'))
        except Error as e:
            flash(f'Database error: {e}', category='error')
            return redirect(url_for('adminStudents'))
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()


@app.route('/stopCheatDetection')
def stop_cheat_detection():
    """Dừng các chức năng phát hiện gian lận"""
    global executor
    print("🛑 Dừng chức năng phát hiện gian lận...")
    
    # Set Globalflag = False để dừng các thread
    utils.Globalflag = False
    time.sleep(2)  # Đợi các thread dừng
    
    # Đóng camera
    if utils.cap and utils.cap.isOpened():
        utils.cap.release()
        utils.cap = None
    
    print("✅ Đã dừng chức năng phát hiện gian lận")
    return jsonify({"status": "stopped"})

if __name__ == '__main__':
    app.run(debug=True)