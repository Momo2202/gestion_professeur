from datetime import timedelta
from pyexpat.errors import messages
from django.db.models import Count, Avg, Q
from django.shortcuts import get_object_or_404, redirect, render
from core.models import (
    Universite, Annexe, Filiere, Classe, Etudiant, Note, Presence,
    Evaluation, Projet, Reclamation, Soumission, EvenementAgenda, Ressource
)
from django.utils import timezone
from django.utils.timezone import now
from core.models.programmation_cours_model import Jour, ProgrammationCours
from django.utils import timezone as dj_timezone


def dashboard(request):
    stats = {
        "universites": Universite.objects.filter(active=True).count(),
        "annexes": Annexe.objects.filter(active=True).count(),
        "filieres": Filiere.objects.filter(active=True).count(),
        "classes": Classe.objects.filter(active=True).count(),
        "etudiants": Etudiant.objects.filter(actif=True).count(),
        "evaluations": Evaluation.objects.count(),
        "projets": Projet.objects.count(),
        "reclamations_en_attente": Reclamation.objects.filter(statut="EN_ATTENTE").count(),
    }

    # --- HIÉRARCHIE ACADÉMIQUE ---
    # 1. Universités par nombre d'annexes
    univ_annexes = Universite.objects.filter(active=True).annotate(
        total_annexes=Count('annexes', filter=Q(annexes__active=True))
    ).order_by('-total_annexes')
    labels21 = [univ.nom for univ in univ_annexes]
    data21 = [univ.total_annexes for univ in univ_annexes]

    # 2. Annexes par université
    annexes_univ = Annexe.objects.filter(active=True).values(
        'universite__nom'
    ).annotate(total=Count('id')).order_by('-total')
    labels22 = [row['universite__nom'] or 'N/A' for row in annexes_univ]
    data22 = [row['total'] for row in annexes_univ]

    # 3. Filieres par université
    filieres_univ = Filiere.objects.filter(active=True).values(
        'annexe__universite__nom'
    ).annotate(total=Count('id')).order_by('-total')
    labels23 = [row['annexe__universite__nom'] or 'N/A' for row in filieres_univ]
    data23 = [row['total'] for row in filieres_univ]

    # 4. Classes par université
    classes_univ = Classe.objects.filter(active=True).values(
        'filiere__annexe__universite__nom'
    ).annotate(total=Count('id')).order_by('-total')
    labels24 = [row['filiere__annexe__universite__nom'] or 'N/A' for row in classes_univ]
    data24 = [row['total'] for row in classes_univ]

    # --- RÉPARTITION DES ÉTUDIANTS ---
    # 5. Étudiants par université (existant)
    etudiants_univ = Etudiant.objects.values("classe__filiere__annexe__universite__nom") \
        .annotate(total=Count("id")).order_by("-total")
    labels1 = [row["classe__filiere__annexe__universite__nom"] or "N/A" for row in etudiants_univ]
    data1 = [row["total"] for row in etudiants_univ]

    # 6. Étudiants par annexe
    etudiants_annexe = Etudiant.objects.values("classe__filiere__annexe__nom") \
        .annotate(total=Count("id")).order_by("-total")
    labels25 = [row["classe__filiere__annexe__nom"] or "N/A" for row in etudiants_annexe]
    data25 = [row["total"] for row in etudiants_annexe]

    # 7. Étudiants par filière
    etudiants_filiere = Etudiant.objects.values("classe__filiere__nom") \
        .annotate(total=Count("id")).order_by("-total")
    labels26 = [row["classe__filiere__nom"] or "N/A" for row in etudiants_filiere]
    data26 = [row["total"] for row in etudiants_filiere]

    # 8. Étudiants par classe (existant)
    etudiants_classe = Etudiant.objects.values("classe__nom") \
        .annotate(total=Count("id")).order_by("-total")
    labels3 = [row["classe__nom"] or "N/A" for row in etudiants_classe]
    data3 = [row["total"] for row in etudiants_classe]

    # --- PERFORMANCES ACADÉMIQUES ---
    # 9. Moyennes par université
    moyennes_univ = Note.objects.values("cours__classe__filiere__annexe__universite__nom") \
        .annotate(moyenne=Avg("valeur")).order_by("-moyenne")
    labels27 = [row["cours__classe__filiere__annexe__universite__nom"] or "N/A" for row in moyennes_univ]
    data27 = [round(row["moyenne"] or 0, 2) for row in moyennes_univ]

    # 10. Moyennes par filière (existant)
    moyennes_filiere = Note.objects.values("cours__classe__filiere__nom") \
        .annotate(moyenne=Avg("valeur")).order_by("-moyenne")
    labels2 = [row["cours__classe__filiere__nom"] or "N/A" for row in moyennes_filiere]
    data2 = [round(row["moyenne"] or 0, 2) for row in moyennes_filiere]

    # 11. Top étudiants par moyenne (existant)
    top_etudiants = Note.objects.values("etudiant__prenom", "etudiant__nom") \
        .annotate(moyenne=Avg("valeur")).order_by("-moyenne")[:10]
    labels7 = [f"{row['etudiant__prenom']} {row['etudiant__nom']}" for row in top_etudiants]
    data7 = [round(row["moyenne"] or 0, 2) for row in top_etudiants]

    # 12. Top 3 étudiants par filière (existant)
    top_etudiants_par_filiere = []
    filieres = Filiere.objects.filter(active=True)
    
    for filiere in filieres:
        etudiants_filiere = Etudiant.objects.filter(
            classe__filiere=filiere, 
            actif=True
        )
        
        for etudiant in etudiants_filiere:
            moyenne = Note.objects.filter(
                etudiant=etudiant
            ).aggregate(moyenne=Avg('valeur'))['moyenne'] or 0
            
            top_etudiants_par_filiere.append({
                'filiere': filiere.nom,
                'etudiant': f"{etudiant.prenom} {etudiant.nom}",
                'moyenne': round(moyenne, 2)
            })
    
    top_etudiants_par_filiere.sort(key=lambda x: (x['filiere'], -x['moyenne']))
    
    filieres_dict = {}
    for item in top_etudiants_par_filiere:
        if item['filiere'] not in filieres_dict:
            filieres_dict[item['filiere']] = []
        if len(filieres_dict[item['filiere']]) < 3:
            filieres_dict[item['filiere']].append(item)
    
    labels19 = []
    data19 = []
    for filiere, etudiants in filieres_dict.items():
        for etudiant in etudiants:
            labels19.append(f"{etudiant['etudiant']} ({filiere})")
            data19.append(etudiant['moyenne'])

    # --- PRÉSENCES ---
    # 13. Taux de présence par université (existant)
    presence_univ = Presence.objects.values("etudiant__classe__filiere__annexe__universite__nom") \
        .annotate(total=Count("id"), 
                 presents=Count("id", filter=Q(present=True))) \
        .order_by("-total")
    labels13 = [row["etudiant__classe__filiere__annexe__universite__nom"] or "N/A" for row in presence_univ]
    data13 = [round((row["presents"] / row["total"]) * 100, 2) if row["total"] > 0 else 0 for row in presence_univ]

    # 14. Taux de présence par filière
    presence_filiere = Presence.objects.values("etudiant__classe__filiere__nom") \
        .annotate(total=Count("id"), 
                 presents=Count("id", filter=Q(present=True))) \
        .order_by("-total")
    labels28 = [row["etudiant__classe__filiere__nom"] or "N/A" for row in presence_filiere]
    data28 = [round((row["presents"] / row["total"]) * 100, 2) if row["total"] > 0 else 0 for row in presence_filiere]

    # 15. Présences par classe (existant)
    presences_classe = Presence.objects.values("etudiant__classe__nom") \
        .annotate(total=Count("id")).order_by("-total")
    labels6 = [row["etudiant__classe__nom"] or "N/A" for row in presences_classe]
    data6 = [row["total"] for row in presences_classe]

    # 16. Évolution des présences par mois (existant)
    presences_mois = Presence.objects.filter(
    date_seance__year=timezone.now().year
    ).values("date_seance__month").annotate(
    total=Count("id")
    ).order_by("date_seance__month")
    labels14 = [f"Mois {row['date_seance__month']}" for row in presences_mois]
    data14 = [row["total"] for row in presences_mois]

    # --- PROJETS ET RÉCLAMATIONS ---
    # 17. Projets par université
    projets_univ = Projet.objects.values("cours__classe__filiere__annexe__universite__nom") \
    .annotate(
        en_cours=Count("id", filter=Q(date_limite__gte=now())),
        termines=Count("id", filter=Q(date_limite__lt=now()))
    ).order_by("-en_cours")

    labels18 = [row["cours__classe__filiere__annexe__universite__nom"] or "N/A" for row in projets_univ]
    data18_en_cours = [row["en_cours"] for row in projets_univ]
    data18_termines = [row["termines"] for row in projets_univ]

    # 18. Réclamations par statut (existant)
    reclamations_statut = Reclamation.objects.values("statut") \
        .annotate(total=Count("id")).order_by("-total")
    labels5 = [row["statut"] for row in reclamations_statut]
    data5 = [row["total"] for row in reclamations_statut]

    # 19. Top étudiants par réclamations (existant)
    top_reclamations = Reclamation.objects.values("etudiant__prenom", "etudiant__nom") \
        .annotate(total=Count("id")).order_by("-total")[:10]
    labels8 = [f"{row['etudiant__prenom']} {row['etudiant__nom']}" for row in top_reclamations]
    data8 = [row["total"] for row in top_reclamations]

    # Taux de présence global
    total_presences = Presence.objects.count()
    total_presents = Presence.objects.filter(present=True).count()
    taux_presence = round((total_presents / total_presences) * 100, 2) if total_presences > 0 else 0

    # --- EMPLOI DU TEMPS ---
    date_reference = dj_timezone.now().date()
    lundi = date_reference - timedelta(days=date_reference.weekday())
    dimanche = lundi + timedelta(days=6)
    
    # Filtrer les programmations pour la semaine courante
    programmations_edt = ProgrammationCours.objects.filter(
        active=True,
        date_debut__lte=dimanche
    ).filter(
        Q(termine=False) | Q(termine=True, date_fin__gte=lundi)
    ).select_related(
        'cours', 'classe__filiere__annexe__universite', 'classe__annee'
    )
    
    # Appliquer les filtres de session
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    if universite_id:
        programmations_edt = programmations_edt.filter(classe__filiere__annexe__universite_id=universite_id)
    if annexe_id:
        programmations_edt = programmations_edt.filter(classe__filiere__annexe_id=annexe_id)
    
    # Construire l'emploi du temps par jour de la semaine
    jours_semaine = [lundi + timedelta(days=i) for i in range(7)]
    emploi_par_jour_index = {i: [] for i in range(7)}
    
    for prog in programmations_edt:
        for jour_nom in prog.get_jours_list():
            for idx, (val, name) in enumerate(Jour.choices):
                if name == jour_nom:
                    jour_date = lundi + timedelta(days=idx)
                    # Vérifier si la programmation est active à cette date précise
                    if ((not prog.termine or prog.date_fin >= jour_date) and 
                        prog.date_debut <= jour_date):
                        emploi_par_jour_index[idx].append(prog)
    
    # Créer les créneaux horaires pour l'affichage
    creneaux_horaires = [
        ('08:00', '09:45'), ('10:00', '12:00'), ('12:15', '14:15'),
        ('14:30', '16:00'), ('17:00', '20:00'), ('20:15', '22:00')
    ]
    
    # Trier les cours par heure de début pour chaque jour
    
    
    context = {
        "stats": stats,
        "taux_presence": taux_presence,
        
        # Données pour l'emploi du temps
         "emploi_par_jour_index": emploi_par_jour_index,
        "jours_semaine": jours_semaine,
        "creneaux_horaires": creneaux_horaires,
        "semaine_courante": lundi,
        "semaine_precedente": lundi - timedelta(days=7),
        "semaine_suivante": lundi + timedelta(days=7),
        "programmations_edt": programmations_edt,
        
        # Données pour les graphiques
        "labels1": labels1, "data1": data1,
        "labels2": labels2, "data2": data2,
        "labels3": labels3, "data3": data3,
        "labels5": labels5, "data5": data5,
        "labels6": labels6, "data6": data6,
        "labels7": labels7, "data7": data7,
        "labels8": labels8, "data8": data8,
        "labels13": labels13, "data13": data13,
        "labels14": labels14, "data14": data14,
        "labels18": labels18, "data18_en_cours": data18_en_cours, "data18_termines": data18_termines,
        "labels19": labels19, "data19": data19,
        "labels21": labels21, "data21": data21,
        "labels22": labels22, "data22": data22,
        "labels23": labels23, "data23": data23,
        "labels24": labels24, "data24": data24,
        "labels25": labels25, "data25": data25,
        "labels26": labels26, "data26": data26,
        "labels27": labels27, "data27": data27,
        "labels28": labels28, "data28": data28,
    }
    
    return render(request, "dashboard/dashboard.html", context)

def dashboard_universite(request):
    # Récupérer l'université connectée depuis la session
    universite_id = request.session.get('universite_id')
    
    if not universite_id:
        messages.warning(request, "Veuillez sélectionner une université pour voir son tableau de bord.")
        return redirect('dashboard')
    
    try:
        universite = Universite.objects.get(id=universite_id, active=True)
    except Universite.DoesNotExist:
        messages.error(request, "Université non trouvée ou inactive.")
        return redirect('dashboard')
    
    # Filtrer toutes les statistiques par l'université connectée
    stats = {
        "annexes": Annexe.objects.filter(universite=universite, active=True).count(),
        "filieres": Filiere.objects.filter(annexe__universite=universite, active=True).count(),
        "classes": Classe.objects.filter(filiere__annexe__universite=universite, active=True).count(),
        "etudiants": Etudiant.objects.filter(
            classe__filiere__annexe__universite=universite, 
            actif=True
        ).count(),
        "evaluations": Evaluation.objects.filter(
            cours__classe__filiere__annexe__universite=universite
        ).count(),
        "projets": Projet.objects.filter(
            cours__classe__filiere__annexe__universite=universite
        ).count(),
        "reclamations_en_attente": Reclamation.objects.filter(
            etudiant__classe__filiere__annexe__universite=universite,
            statut="EN_ATTENTE"
        ).count(),
    }

    # --- HIÉRARCHIE ACADÉMIQUE (pour cette université uniquement) ---
    # 1. Annexes de cette université
    annexes_univ = Annexe.objects.filter(universite=universite, active=True)
    labels22 = [annexe.nom for annexe in annexes_univ]
    data22 = [annexe.filieres.filter(active=True).count() for annexe in annexes_univ]

    # 2. Filieres par annexe
    filieres_annexe = Filiere.objects.filter(
        annexe__universite=universite, 
        active=True
    ).values('annexe__nom').annotate(total=Count('id')).order_by('-total')
    labels23 = [row['annexe__nom'] or 'N/A' for row in filieres_annexe]
    data23 = [row['total'] for row in filieres_annexe]

    # 3. Classes par filière
    classes_filiere = Classe.objects.filter(
        filiere__annexe__universite=universite, 
        active=True
    ).values('filiere__nom').annotate(total=Count('id')).order_by('-total')
    labels24 = [row['filiere__nom'] or 'N/A' for row in classes_filiere]
    data24 = [row['total'] for row in classes_filiere]

    # --- RÉPARTITION DES ÉTUDIANTS (pour cette université) ---
    # 4. Étudiants par annexe
    etudiants_annexe = Etudiant.objects.filter(
        classe__filiere__annexe__universite=universite,
        actif=True
    ).values("classe__filiere__annexe__nom") \
    .annotate(total=Count("id")).order_by("-total")
    labels25 = [row["classe__filiere__annexe__nom"] or "N/A" for row in etudiants_annexe]
    data25 = [row["total"] for row in etudiants_annexe]

    # 5. Étudiants par filière
    etudiants_filiere = Etudiant.objects.filter(
        classe__filiere__annexe__universite=universite,
        actif=True
    ).values("classe__filiere__nom") \
    .annotate(total=Count("id")).order_by("-total")
    labels26 = [row["classe__filiere__nom"] or "N/A" for row in etudiants_filiere]
    data26 = [row["total"] for row in etudiants_filiere]

    # 6. Étudiants par classe
    etudiants_classe = Etudiant.objects.filter(
        classe__filiere__annexe__universite=universite,
        actif=True
    ).values("classe__nom") \
    .annotate(total=Count("id")).order_by("-total")
    labels3 = [row["classe__nom"] or "N/A" for row in etudiants_classe]
    data3 = [row["total"] for row in etudiants_classe]

    # --- PERFORMANCES ACADÉMIQUES (pour cette université) ---
    # 7. Moyennes par filière
    moyennes_filiere = Note.objects.filter(
        cours__classe__filiere__annexe__universite=universite
    ).values("cours__classe__filiere__nom") \
    .annotate(moyenne=Avg("valeur")).order_by("-moyenne")
    labels2 = [row["cours__classe__filiere__nom"] or "N/A" for row in moyennes_filiere]
    data2 = [round(row["moyenne"] or 0, 2) for row in moyennes_filiere]

    # 8. Top étudiants par moyenne
    top_etudiants = Note.objects.filter(
        cours__classe__filiere__annexe__universite=universite
    ).values("etudiant__prenom", "etudiant__nom") \
    .annotate(moyenne=Avg("valeur")).order_by("-moyenne")[:10]
    labels7 = [f"{row['etudiant__prenom']} {row['etudiant__nom']}" for row in top_etudiants]
    data7 = [round(row["moyenne"] or 0, 2) for row in top_etudiants]

    # 9. Top 3 étudiants par filière
    top_etudiants_par_filiere = []
    filieres = Filiere.objects.filter(annexe__universite=universite, active=True)
    
    for filiere in filieres:
        etudiants_filiere = Etudiant.objects.filter(
            classe__filiere=filiere, 
            actif=True
        )
        
        for etudiant in etudiants_filiere:
            moyenne = Note.objects.filter(
                etudiant=etudiant,
                cours__classe__filiere__annexe__universite=universite
            ).aggregate(moyenne=Avg('valeur'))['moyenne'] or 0
            
            top_etudiants_par_filiere.append({
                'filiere': filiere.nom,
                'etudiant': f"{etudiant.prenom} {etudiant.nom}",
                'moyenne': round(moyenne, 2)
            })
    
    top_etudiants_par_filiere.sort(key=lambda x: (x['filiere'], -x['moyenne']))
    
    filieres_dict = {}
    for item in top_etudiants_par_filiere:
        if item['filiere'] not in filieres_dict:
            filieres_dict[item['filiere']] = []
        if len(filieres_dict[item['filiere']]) < 3:
            filieres_dict[item['filiere']].append(item)
    
    labels19 = []
    data19 = []
    for filiere, etudiants in filieres_dict.items():
        for etudiant in etudiants:
            labels19.append(f"{etudiant['etudiant']} ({filiere})")
            data19.append(etudiant['moyenne'])

    # --- PRÉSENCES (pour cette université) ---
    # 10. Taux de présence par filière
    presence_filiere = Presence.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite
    ).values("etudiant__classe__filiere__nom") \
    .annotate(total=Count("id"), 
             presents=Count("id", filter=Q(present=True))) \
    .order_by("-total")
    labels28 = [row["etudiant__classe__filiere__nom"] or "N/A" for row in presence_filiere]
    data28 = [round((row["presents"] / row["total"]) * 100, 2) if row["total"] > 0 else 0 for row in presence_filiere]

    # 11. Présences par classe
    presences_classe = Presence.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite
    ).values("etudiant__classe__nom") \
    .annotate(total=Count("id")).order_by("-total")
    labels6 = [row["etudiant__classe__nom"] or "N/A" for row in presences_classe]
    data6 = [row["total"] for row in presences_classe]

    # 12. Évolution des présences par mois
    presences_mois = Presence.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite,
        date_seance__year=timezone.now().year
    ).values("date_seance__month").annotate(
        total=Count("id")
    ).order_by("date_seance__month")
    labels14 = [f"Mois {row['date_seance__month']}" for row in presences_mois]
    data14 = [row["total"] for row in presences_mois]

    # --- PROJETS ET RÉCLAMATIONS (pour cette université) ---
    # 13. Projets par statut
    projets_univ = Projet.objects.filter(
        cours__classe__filiere__annexe__universite=universite
    ).values("cours__classe__filiere__annexe__nom") \
    .annotate(
        en_cours=Count("id", filter=Q(date_limite__gte=now())),
        termines=Count("id", filter=Q(date_limite__lt=now()))
    ).order_by("-en_cours")

    labels18 = [row["cours__classe__filiere__annexe__nom"] or "N/A" for row in projets_univ]
    data18_en_cours = [row["en_cours"] for row in projets_univ]
    data18_termines = [row["termines"] for row in projets_univ]

    # 14. Réclamations par statut
    reclamations_statut = Reclamation.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite
    ).values("statut") \
    .annotate(total=Count("id")).order_by("-total")
    labels5 = [row["statut"] for row in reclamations_statut]
    data5 = [row["total"] for row in reclamations_statut]

    # 15. Top étudiants par réclamations
    top_reclamations = Reclamation.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite
    ).values("etudiant__prenom", "etudiant__nom") \
    .annotate(total=Count("id")).order_by("-total")[:10]
    labels8 = [f"{row['etudiant__prenom']} {row['etudiant__nom']}" for row in top_reclamations]
    data8 = [row["total"] for row in top_reclamations]

    # Taux de présence global pour cette université
    total_presences = Presence.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite
    ).count()
    total_presents = Presence.objects.filter(
        etudiant__classe__filiere__annexe__universite=universite,
        present=True
    ).count()
    taux_presence = round((total_presents / total_presences) * 100, 2) if total_presences > 0 else 0

    # --- EMPLOI DU TEMPS (pour cette université) ---
    date_reference = dj_timezone.now().date()
    lundi = date_reference - timedelta(days=date_reference.weekday())
    dimanche = lundi + timedelta(days=6)
    
    # Filtrer les programmations pour la semaine courante et cette université
    programmations_edt = ProgrammationCours.objects.filter(
        active=True,
        date_debut__lte=dimanche,
        classe__filiere__annexe__universite=universite
    ).filter(
        Q(termine=False) | Q(termine=True, date_fin__gte=lundi)
    ).select_related(
        'cours', 'classe__filiere__annexe__universite', 'classe__annee'
    )
    
    # Appliquer les filtres de session d'annexe
    annexe_id = request.session.get('annexe_id')
    if annexe_id:
        programmations_edt = programmations_edt.filter(classe__filiere__annexe_id=annexe_id)
    
    # Construire l'emploi du temps par jour de la semaine
    jours_semaine = [lundi + timedelta(days=i) for i in range(7)]
    emploi_par_jour_index = {i: [] for i in range(7)}
    
    for prog in programmations_edt:
        for jour_nom in prog.get_jours_list():
            for idx, (val, name) in enumerate(Jour.choices):
                if name == jour_nom:
                    jour_date = lundi + timedelta(days=idx)
                    # Vérifier si la programmation est active à cette date précise
                    if ((not prog.termine or prog.date_fin >= jour_date) and 
                        prog.date_debut <= jour_date):
                        emploi_par_jour_index[idx].append(prog)
    
    # Créer les créneaux horaires pour l'affichage
    creneaux_horaires = [
        ('08:00', '09:45'), ('10:00', '12:00'), ('12:15', '14:15'),
        ('14:30', '16:00'), ('17:00', '20:00'), ('20:15', '22:00')
    ]
    
    context = {
        "universite": universite,
        "stats": stats,
        "taux_presence": taux_presence,
        
        # Données pour l'emploi du temps
        "emploi_par_jour_index": emploi_par_jour_index,
        "jours_semaine": jours_semaine,
        "creneaux_horaires": creneaux_horaires,
        "semaine_courante": lundi,
        "semaine_precedente": lundi - timedelta(days=7),
        "semaine_suivante": lundi + timedelta(days=7),
        "programmations_edt": programmations_edt,
        
        # Données pour les graphiques
        "labels2": labels2, "data2": data2,
        "labels3": labels3, "data3": data3,
        "labels5": labels5, "data5": data5,
        "labels6": labels6, "data6": data6,
        "labels7": labels7, "data7": data7,
        "labels8": labels8, "data8": data8,
        "labels14": labels14, "data14": data14,
        "labels18": labels18, "data18_en_cours": data18_en_cours, "data18_termines": data18_termines,
        "labels19": labels19, "data19": data19,
        "labels22": labels22, "data22": data22,
        "labels23": labels23, "data23": data23,
        "labels24": labels24, "data24": data24,
        "labels25": labels25, "data25": data25,
        "labels26": labels26, "data26": data26,
        "labels28": labels28, "data28": data28,
    }
    
    return render(request, "dashboard/dashboard_universite.html", context)