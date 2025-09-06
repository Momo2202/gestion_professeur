# cours_views.py
from django.shortcuts import render, redirect, get_object_or_404
from core.models.cours_model import Cours
from django.contrib import messages
from django.core.exceptions import ValidationError

def cours_list(request):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours_list = Cours.objects.filter(active=True)
    
    # Statistiques
    total_cours = cours_list.count()
    
    return render(request, 'cours/cours_list.html', {
        'cours_list': cours_list,
        'total_cours': total_cours
    })

def cours_detail(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours = get_object_or_404(Cours, pk=pk)
    return render(request, 'cours/cours_detail.html', {'cours': cours})

def cours_create(request):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    if request.method == 'POST':
        titre = request.POST.get('titre')
        
        try:
            Cours.objects.create(titre=titre)
            messages.success(request, f"Le cours '{titre}' a été créé avec succès ✅")
            return redirect('cours_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'cours/cours_form.html')
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
    
    return render(request, 'cours/cours_form.html')

def cours_update(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours = get_object_or_404(Cours, pk=pk)
    
    if request.method == 'POST':
        titre = request.POST.get('titre')
        
        try:
            cours.titre = titre
            cours.save()
            messages.success(request, f"Le cours '{cours.titre}' a été mis à jour avec succès ✅")
            return redirect('cours_list')
        except ValidationError as e:
            messages.error(request, str(e))
            return render(request, 'cours/cours_form.html', {'cours': cours})
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
    
    return render(request, 'cours/cours_form.html', {'cours': cours})

def cours_delete(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours = get_object_or_404(Cours, pk=pk)
    titre = cours.titre
    cours.soft_delete()
    messages.success(request, f"Le cours '{titre}' a été désactivé avec succès ✅")
    return redirect('cours_list')

def cours_archives(request):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours_list = Cours.objects.filter(active=False)
    
    # Statistiques pour les archives
    total_archives = cours_list.count()
    
    return render(request, 'cours/cours_archives.html', {
        'cours_list': cours_list,
        'total_archives': total_archives
    })

def cours_restore(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('etudiant_list')
    
    cours = get_object_or_404(Cours, pk=pk)
    
    try:
        cours.restore()
        messages.success(request, f"Le cours '{cours.titre}' a été restauré avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('cours_archives')