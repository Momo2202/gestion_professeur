from urllib import request
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from datetime import datetime
from django.contrib.auth.decorators import login_required

from core.models.evenement_model import EvenementAgenda


@login_required
def agenda_calendrier(request):
    return render(request, 'agenda/calendrier.html')

@login_required
def agenda_liste(request):
    now = timezone.now()

    # Événements à venir
    evenements_a_venir = EvenementAgenda.objects.filter(
        date_debut__gte=now
    ).order_by('date_debut')

    # Événements passés (10 derniers)
    evenements_passes = EvenementAgenda.objects.filter(
        date_fin__lt=now
    ).order_by('-date_debut')[:10]

    return render(request, 'agenda/liste.html', {
        'evenements_a_venir': evenements_a_venir,
        'evenements_passes': evenements_passes,
    })

@login_required
def ajouter_evenement(request):
    date_prefill = request.GET.get('date')  # récupère la date si double clic

    # Valeurs par défaut pour le formulaire
    context = {
        'date_prefill': date_prefill,
        'titre': '',
        'description': '',
        'type_evenement': 'COURS',  # valeur par défaut
        'date_debut': '',
        'date_fin': '',
        'lieu': '',
        'rappel': False,
        'evenement_model': EvenementAgenda,  # pour accéder aux choix
    }

    if request.method == 'POST':
        context['titre'] = request.POST.get('titre', '')
        context['description'] = request.POST.get('description', '')
        context['type_evenement'] = request.POST.get('type_evenement', 'COURS')
        context['date_debut'] = request.POST.get('date_debut', '')
        context['date_fin'] = request.POST.get('date_fin', '')
        context['lieu'] = request.POST.get('lieu', '')
        context['rappel'] = request.POST.get('rappel') == 'on'

        try:
            date_debut_dt = timezone.make_aware(datetime.strptime(context['date_debut'], '%Y-%m-%dT%H:%M'))
            date_fin_dt = timezone.make_aware(datetime.strptime(context['date_fin'], '%Y-%m-%dT%H:%M'))

            if date_debut_dt >= date_fin_dt:
                messages.error(request, "❌ La date de fin doit être postérieure à la date de début")
                return render(request, 'agenda/ajouter_evenement.html', context)

            EvenementAgenda.objects.create(
                titre=context['titre'],
                description=context['description'],
                type_evenement=context['type_evenement'],
                date_debut=date_debut_dt,
                date_fin=date_fin_dt,
                lieu=context['lieu'],
                rappel=context['rappel']
            )
            messages.success(request, "✅ Événement ajouté avec succès")
            return redirect('agenda_liste')

        except Exception as e:
            messages.error(request, f"❌ Erreur: {str(e)}")
            return render(request, 'agenda/ajouter_evenement.html', context)

    return render(request, 'agenda/ajouter_evenement.html', context)

@login_required
def modifier_evenement(request, evenement_id):
    evenement = get_object_or_404(EvenementAgenda, id=evenement_id)
    
    if request.method == 'POST':
        evenement.titre = request.POST.get('titre')
        evenement.description = request.POST.get('description', '')
        evenement.type_evenement = request.POST.get('type_evenement')
        evenement.lieu = request.POST.get('lieu', '')
        evenement.rappel = request.POST.get('rappel') == 'on'
        
        try:
            date_debut = request.POST.get('date_debut')
            date_fin = request.POST.get('date_fin')
            evenement.date_debut = timezone.make_aware(datetime.strptime(date_debut, '%Y-%m-%dT%H:%M'))
            evenement.date_fin = timezone.make_aware(datetime.strptime(date_fin, '%Y-%m-%dT%H:%M'))
            
            if evenement.date_debut >= evenement.date_fin:
                messages.error(request, "❌ La date de fin doit être postérieure à la date de début")
                return render(request, 'agenda/modifier_evenement.html', {'evenement': evenement})
            
            evenement.save()
            messages.success(request, "✅ Événement modifié avec succès")
            return redirect('agenda_liste')
        
        except Exception as e:
            messages.error(request, f"❌ Erreur: {str(e)}")
    
    return render(request, 'agenda/modifier_evenement.html', {'evenement': evenement})

@login_required
def supprimer_evenement(request, evenement_id):
    evenement = get_object_or_404(EvenementAgenda, id=evenement_id)
    
    if request.method == 'POST':
        evenement.delete()
        messages.success(request, "✅ Événement supprimé avec succès")
        return redirect('agenda_liste')
    
    return render(request, 'agenda/supprimer_evenement.html', {'evenement': evenement})

@login_required
def evenements_json(request):
    evenements = EvenementAgenda.objects.all()
    
    events = []
    for event in evenements:
        events.append({
            'id': event.id,
            'title': event.titre,
            'start': event.date_debut.isoformat(),
            'end': event.date_fin.isoformat(),
            'description': event.description,
            'type': event.type_evenement,
            'lieu': event.lieu,
            'backgroundColor': get_color_for_type(event.type_evenement),
            'textColor': '#ffffff',
            'borderColor': get_color_for_type(event.type_evenement),
        })
    
    return JsonResponse(events, safe=False)

def get_color_for_type(event_type):
    colors = {
        'COURS': '#3498db',
        'REUNION': '#e74c3c',
        'EXAMEN': '#f39c12',
        'RENDEZVOUS': '#2ecc71',
        'AUTRE': '#9b59b6',
    }
    return colors.get(event_type, '#95a5a6')