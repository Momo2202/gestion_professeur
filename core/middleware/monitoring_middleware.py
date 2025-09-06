# core/middleware/monitoring_middleware.py
import time
import logging
from django.db import connection
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

class PerformanceMonitoringMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Mesure du temps de traitement
        start_time = time.time()
        
        # Mesure des requêtes DB initiales
        initial_queries = len(connection.queries)
        
        response = self.get_response(request)
        
        # Calcul des métriques
        duration = time.time() - start_time
        total_queries = len(connection.queries) - initial_queries
        
        # Enregistrement des métriques
        if duration > 0.5:  # Seuil pour les requêtes lentes
            logger.warning(
                f"Slow request: {request.path} took {duration:.2f} seconds, {total_queries} queries",
                extra={
                    'duration': duration,
                    'path': request.path,
                    'method': request.method,
                    'queries': total_queries,
                }
            )
        
        # Stocker les métriques pour le monitoring
        self.store_metrics(request.path, duration, total_queries)
        
        # Ajout des headers de performance
        response['X-Process-Time'] = f'{duration:.2f}s'
        response['X-DB-Queries'] = str(total_queries)
        
        return response

    def store_metrics(self, path, duration, queries):
        """Stocke les métriques pour l'affichage dans le monitoring"""
        cache_key = f'request_metrics_{path.replace("/", "_")}'
        metrics = cache.get(cache_key, [])
        
        metrics.append({
            'timestamp': time.time(),
            'duration': duration,
            'queries': queries
        })
        
        # Garder seulement les 100 dernières métriques
        if len(metrics) > 100:
            metrics = metrics[-100:]
        
        cache.set(cache_key, metrics, 3600)  # Expire après 1 heure

    def process_exception(self, request, exception):
        logger.error(
            f"Exception in request: {request.path}",
            exc_info=True,
            extra={
                'path': request.path,
                'method': request.method,
            }
        )