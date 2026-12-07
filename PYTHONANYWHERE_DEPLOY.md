# Deploying FreshRoute to PythonAnywhere

## 1. Clone the repository on PythonAnywhere
Open a **Bash console** on PythonAnywhere and run:
```bash
git clone https://github.com/AlisherOP/FreshRoute.git
cd FreshRoute
```

## 2. Create a virtual environment & install dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Create your production `.env` file
Generate a strong `SECRET_KEY`:
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Create `.env` in the project root (`~/FreshRoute/.env`):
```env
SECRET_KEY=paste-your-generated-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
SECURE_SSL_REDIRECT=True
USE_SQLITE=True
```
*(Replace `yourusername` with your actual PythonAnywhere username.)*

## 4. Run migrations & collect static files
```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 5. Configure the Web App on PythonAnywhere
1. Go to the **Web** tab -> **Add a new web app** -> **Manual configuration** -> choose your Python version.
2. Under **Virtualenv**, enter the path to your venv:
   `/home/yourusername/FreshRoute/venv`
3. Open the **WSGI configuration file** and replace its contents with:
   ```python
   import os
   import sys

   path = '/home/yourusername/FreshRoute'
   if path not in sys.path:
       sys.path.insert(0, path)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'FreshRoute.settings'

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
4. Under **Static files**, add these two mappings:
   - URL: `/static/` -> Directory: `/home/yourusername/FreshRoute/staticfiles`
   - URL: `/media/` -> Directory: `/home/yourusername/FreshRoute/media`
5. Click **Reload yourusername.pythonanywhere.com**.
