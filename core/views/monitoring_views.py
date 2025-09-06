# core/views/monitoring_views.py
import psutil
import time
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import user_passes_test
from django.db import connection
from django.core.cache import cache
from django.conf import settings

def is_professeur(user):
    return user.is_authenticated and user.role == "PROFESSEUR"

@user_passes_test(is_professeur)
def monitoring_dashboard(request):
    # Récupération des métriques système
    cpu_percent = psutil.cpu_percent()
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Métriques de la base de données
    db_tables = len(connection.introspection.table_names())
    
    # Récupérer l'historique pour les graphiques
    cache_key = 'monitoring_history'
    history = cache.get(cache_key, [])
    
    context = {
        'cpu_percent': cpu_percent,
        'memory_total': round(memory.total / (1024 * 1024), 1),  # MB
        'memory_used': round(memory.used / (1024 * 1024), 1),    # MB
        'memory_percent': memory.percent,
        'disk_total': round(disk.total / (1024 * 1024 * 1024), 1),  # GB
        'disk_used': round(disk.used / (1024 * 1024 * 1024), 1),    # GB
        'disk_percent': disk.percent,
        'db_tables': db_tables,
        'history_json': json.dumps(history[-30:]) if history else '[]',  # 30 dernières mesures
    }
    
    return render(request, 'monitoring/dashboard.html', context)

@user_passes_test(is_professeur)
def monitoring_api(request):
    # Métriques système actuelles
    cpu_percent = psutil.cpu_percent()
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Métriques de la base de données
    db_tables = len(connection.introspection.table_names())
    
    # Stocker les données historiques
    cache_key = 'monitoring_history'
    history = cache.get(cache_key, [])
    
    current_time = int(time.time())
    
    # Ajouter les données actuelles à l'historique
    history.append({
        'timestamp': current_time,
        'time_label': time.strftime('%H:%M:%S', time.localtime(current_time)),
        'cpu': cpu_percent,
        'memory': memory.percent,
        'disk': disk.percent,
    })
    
    # Garder seulement les 60 dernières mesures
    if len(history) > 60:
        history = history[-60:]
    
    cache.set(cache_key, history, 300)  # Expire après 5 minutes
    
    return JsonResponse({
        'cpu': cpu_percent,
        'memory': {
            'total': memory.total,
            'used': memory.used,
            'percent': memory.percent
        },
        'disk': {
            'total': disk.total,
            'used': disk.used,
            'percent': disk.percent
        },
        'database': {
            'tables': db_tables,
        },
        'history': history
    })