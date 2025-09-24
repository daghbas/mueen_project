#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ملف تشغيل تطبيق Mueen
يحتوي على إعدادات مختلفة لتشغيل التطبيق في بيئات مختلفة
"""

import os
import sys
from app import create_app

def run_development():
    """تشغيل التطبيق في وضع التطوير"""
    print("تشغيل تطبيق Mueen في وضع التطوير...")
    app = create_app('development')
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=True,
        use_reloader=True
    )

def run_production():
    """تشغيل التطبيق في وضع الإنتاج"""
    print("تشغيل تطبيق Mueen في وضع الإنتاج...")
    app = create_app('production')

    # استخدام Gunicorn في الإنتاج
    try:
        import gunicorn.app.wsgiapp as wsgi
        sys.argv = [
            'gunicorn',
            '--bind', '0.0.0.0:5000',
            '--workers', '4',
            '--timeout', '120',
            'app:app'
        ]
        wsgi.run()
    except ImportError:
        print("تحذير: Gunicorn غير مثبت، سيتم استخدام خادم Flask المدمج")
        app.run(host='0.0.0.0', port=5000, debug=False)

def setup_environment():
    """إعداد متغيرات البيئة الافتراضية"""
    env_vars = {
        'FLASK_APP': 'app.py',
        'FLASK_ENV': 'development',
        'SECRET_KEY': 'mueen-secret-key-change-in-production',
        'JWT_SECRET_KEY': 'jwt-secret-key-change-in-production'
    }

    for key, value in env_vars.items():
        if key not in os.environ:
            os.environ[key] = value

def main():
    """الدالة الرئيسية"""
    setup_environment()

    # تحديد وضع التشغيل من المعاملات أو متغيرات البيئة
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    else:
        mode = os.environ.get('FLASK_ENV', 'development').lower()

    if mode == 'production':
        run_production()
    else:
        run_development()

if __name__ == '__main__':
    main()
