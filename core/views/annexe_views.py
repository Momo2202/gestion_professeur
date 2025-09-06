# annexe_views.py
from django.shortcuts import render, redirect, get_object_or_404
from core.models import Annexe, Universite
from django.contrib import messages
from django.core.exceptions import ValidationError

def annexe_list(request):
    user = request.user
    universite_id = request.session.get('universite_id')
    universite = None

    if user.role == "PROFESSEUR":
        if universite_id:
            universite = get_object_or_404(Universite, id=universite_id)
            annexes = Annexe.objects.filter(
                universite=universite, 
                active=True
            ).select_related('universite')
        else:
            annexes = Annexe.objects.filter(
                active=True
            ).select_related('universite')
    
    # Statistiques
    total_annexes = annexes.count()
    
    return render(request, 'annexe/annexe_list.html', {
        'annexes': annexes, 
        'universite': universite,
        'total_annexes': total_annexes
    })

def annexe_detail(request, pk):
    annexe = get_object_or_404(Annexe, pk=pk)
    return render(request, 'annexe/annexe_detail.html', {'annexe': annexe})

def annexe_create(request):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Vous n'avez pas l'autorisation ❌")
        return redirect('login')

    universite_id = request.session.get('universite_id')
    universites = Universite.objects.filter(id=universite_id) if universite_id else Universite.objects.all()

    if request.method == 'POST':
        nom = request.POST.get('nom')
        localisation = request.POST.get('localisation')
        universite_id = request.POST.get('universite')
        
        try:
            universite = get_object_or_404(Universite, id=universite_id)
            Annexe.objects.create(nom=nom, localisation=localisation, universite=universite)
            messages.success(request, f"L'annexe '{nom}' a été créée avec succès ✅")
            return redirect('annexe_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'annexe/annexe_form.html', {'universites': universites})
    
    return render(request, 'annexe/annexe_form.html', {'universites': universites})

def annexe_update(request, pk):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Vous n'avez pas l'autorisation ❌")
        return redirect('login')

    annexe = get_object_or_404(Annexe, pk=pk)
    universite_id = request.session.get('universite_id')
    universites = Universite.objects.filter(id=universite_id) if universite_id else Universite.objects.all()

    if request.method == 'POST':
        nom = request.POST.get('nom')
        localisation = request.POST.get('localisation')
        universite_id = request.POST.get('universite')
        
        try:
            universite = get_object_or_404(Universite, id=universite_id)
            annexe.nom = nom
            annexe.localisation = localisation
            annexe.universite = universite
            annexe.save()
            
            messages.success(request, f"L'annexe '{annexe.nom}' a été mise à jour avec succès ✅")
            return redirect('annexe_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'annexe/annexe_form.html', {'annexe': annexe, 'universites': universites})
    
    return render(request, 'annexe/annexe_form.html', {'annexe': annexe, 'universites': universites})

def annexe_delete(request, pk):
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Vous n'avez pas l'autorisation ❌")
        return redirect('login')

    annexe = get_object_or_404(Annexe, pk=pk)
    nom = annexe.nom
    annexe.soft_delete()
    messages.success(request, f"L'annexe '{nom}' a été désactivée avec succès ✅")
    return redirect('annexe_list')

def annexe_archives(request):
    """Afficher les annexes désactivées"""
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Vous n'avez pas l'autorisation ❌")
        return redirect('login')
    
    annexes = Annexe.objects.filter(active=False).select_related('universite')
    
    # Statistiques pour les archives
    total_archives = annexes.count()
    
    return render(request, 'annexe/annexe_archives.html', {
        'annexes': annexes,
        'total_archives': total_archives
    })

def annexe_restore(request, pk):
    """Restaurer une annexe désactivée"""
    if request.user.role != "PROFESSEUR":
        messages.error(request, "Vous n'avez pas l'autorisation ❌")
        return redirect('login')
    
    annexe = get_object_or_404(Annexe, pk=pk)
    
    try:
        annexe.restore()
        messages.success(request, f"L'annexe '{annexe.nom}' a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('annexe_archives')