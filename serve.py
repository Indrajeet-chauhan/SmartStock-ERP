from waitress import serve
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("=" * 60)
    print(" SmartStock ERP is running in Multi-User Production Mode")
    print(" Access locally on this PC:      http://localhost:5000")
    print(" Access from other devices:      http://<YOUR_LOCAL_IP>:5000")
    print("=" * 60)
    serve(app, host='0.0.0.0', port=5000, threads=8)