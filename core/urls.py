from django import views
from django.urls import path
from core.views import (
    annee_views, etudiant_views, cours_views, classe_views, evenement_views,
    filiere_views, messagerie_views, monitoring_views, notes_views, projet_views, reclamation_views, universite_views, ressource_views, auth_views, views_demande,annexe_views,programmation_views,presence_views,
    evaluation_views,dashboard_views
)

urlpatterns = [
    # -----------------------------------
    # Années Académiques
    # -----------------------------------
    
    path('annees/', annee_views.annee_list, name='annee_list'),
    path('annees/archives/', annee_views.annee_archives, name='annee_archives'),
    path('annee/ajouter/', annee_views.annee_create, name='annee_create'),
    path('annee/modifier/<int:pk>/', annee_views.annee_update, name='annee_update'),
    path('annee/desactiver/<int:pk>/', annee_views.annee_delete, name='annee_delete'),
    path('annee/restaurer/<int:pk>/', annee_views.annee_restore, name='annee_restore'),
    path('projet/<int:projet_id>/assigner-sujet-groupe/', projet_views.assigner_sujet_groupe, name='assigner_sujet_groupe'),
    path('dashboard/universite/', dashboard_views.dashboard_universite, name='dashboard_universite'),
    path('monitoring/', monitoring_views.monitoring_dashboard, name='monitoring_dashboard'),
    path('monitoring/api/', monitoring_views.monitoring_api, name='monitoring_api'),

    # -----------------------------------
    # Étudiants
    # -----------------------------------
    path('etudiants/', etudiant_views.classe_list_for_etudiants, name='etudiant_list'),
    
    # Nouvelles URLs
    path('classes/etudiants', etudiant_views.classe_list_for_etudiants, name='classe_list_for_etudiants'),
    path('etudiants/classe/<int:classe_id>/', etudiant_views.etudiant_list, name='etudiant_list_by_classe'),
    
    # Conserver les autres URLs existantes
    path('etudiants/', etudiant_views.etudiant_list, name='etudiant_list'),
    path('etudiants/classe/<int:classe_id>/', etudiant_views.etudiant_list, name='etudiant_list_classe'),
    path('etudiant/ajouter/', etudiant_views.etudiant_create, name='etudiant_create'),
    path('etudiant/ajouter/classe/<int:classe_id>/', etudiant_views.etudiant_create, name='etudiant_create_classe'),
    path('etudiant/modifier/<int:pk>/', etudiant_views.etudiant_update, name='etudiant_update'),
    path('etudiant/supprimer/<int:pk>/', etudiant_views.etudiant_delete, name='etudiant_delete'),
    path('etudiants/archives/', etudiant_views.etudiant_archives, name='etudiant_archives'),
    path('etudiants/restore/<int:pk>/', etudiant_views.etudiant_restore, name='etudiant_restore'),
    path('emploi-du-temps/', programmation_views.emploi_du_temps, name='emploi_du_temps'),
    path('emploi-du-temps/classe/<int:classe_id>/', programmation_views.emploi_du_temps, name='emploi_du_temps_classe'),
    path('programmation/<int:pk>/terminer/', programmation_views.programmation_terminer, name='programmation_terminer'),
    # -----------------------------------
    # Cours
    # -----------------------------------
    path('cours/', cours_views.cours_list, name='cours_list'),
    path('cours/archives', cours_views.cours_archives, name='cours_archives'),
    path('cours/restore', cours_views.cours_restore, name='cours_restore'),
    path('cours/create/', cours_views.cours_create, name='cours_create'),
    path('cours/update/<int:pk>/', cours_views.cours_update, name='cours_update'),
    path('cours/delete/<int:pk>/', cours_views.cours_delete, name='cours_delete'),

    # -----------------------------------
    # Classes
    # -----------------------------------
    path('classes/', classe_views.classe_list, name='classe_list'),
    path('classes/archives', classe_views.classe_archives, name='classe_archives'),
    path('classes/restore', classe_views.classe_restore, name='classe_restore'),
    path('classes/create/', classe_views.classe_create, name='classe_create'),
    path('classes/update/<int:pk>/', classe_views.classe_update, name='classe_update'),
    path('classes/delete/<int:pk>/', classe_views.classe_delete, name='classe_delete'),

    # -----------------------------------
    # Filières
    # -----------------------------------
    path('filieres/', filiere_views.filiere_list, name='filiere_list'),
    path('filieres/archives/', filiere_views.filiere_archives, name='filiere_archives'),
    path('filieres/create/', filiere_views.filiere_create, name='filiere_create'),
    path('filieres/update/<int:pk>/', filiere_views.filiere_update, name='filiere_update'),
    path('filieres/delete/<int:pk>/', filiere_views.filiere_delete, name='filiere_delete'),
    path('filieres/restore/<int:pk>/', filiere_views.filiere_restore, name='filiere_restore'),
    path('api/filieres-by-annee/', filiere_views.filieres_by_annee, name='filieres_by_annee'),
    path('api/annees-by-universite/<int:universite_id>/', filiere_views.get_annees_by_universite, name='get_annees_by_universite'),

    # -----------------------------------
    # Universités
    # -----------------------------------
    path('universites/', universite_views.universite_list, name='universite_list'),
    path('universites/archives/', universite_views.universite_archives, name='universite_archives'),
    path('universite/ajouter/', universite_views.universite_create, name='universite_create'),
    path('universite/modifier/<int:pk>/', universite_views.universite_update, name='universite_update'),
    path('universite/desactiver/<int:pk>/', universite_views.universite_delete, name='universite_delete'),
    path('universite/restaurer/<int:pk>/', universite_views.universite_restore, name='universite_restore'),

    

    # -----------------------------------
    # Authentification et demandes
    # -----------------------------------
    path('demande/', views_demande.demande_compte, name='demande_compte'),
    path('demandes/', auth_views.liste_demandes, name='liste_demandes'),
    path('demandes/valider/<int:demande_id>/', auth_views.valider_demande, name='valider_demande'),
    path('demandes/refuser/<int:demande_id>/', auth_views.refuser_demande, name='refuser_demande'),
    path('', auth_views.login_view, name='login'),
    path('login/', auth_views.login_view, name='login'),    path('logout/', auth_views.logout_view, name='logout'),
        
        # Annexes
    path('annexes/', annexe_views.annexe_list, name='annexe_list'),
    path('annexes/archives/', annexe_views.annexe_archives, name='annexe_archives'),
    path('annexes/create/', annexe_views.annexe_create, name='annexe_create'),
    path('annexes/update/<int:pk>/', annexe_views.annexe_update, name='annexe_update'),
    path('annexes/delete/<int:pk>/', annexe_views.annexe_delete, name='annexe_delete'),
    path('annexes/restore/<int:pk>/', annexe_views.annexe_restore, name='annexe_restore'),

    path('ressources/', ressource_views.classes_et_ressources, name='classes_et_ressources'),
    path('ressources/ajouter/<int:programmation_id>/', ressource_views.ressource_create, name='ressource_create_with_programmation'),
    path('ressources/ajouter/', ressource_views.ressource_create, name='ressource_create'),
    path('ressources/update/<int:pk>/', ressource_views.ressource_update, name='ressource_update'),
    path('ressources/delete/<int:pk>/', ressource_views.ressource_delete, name='ressource_delete'),
    path('classes-ressources/', ressource_views.classes_et_ressources, name='classes_et_ressources'),

    path('programmation/<int:programmation_id>/ressources/', ressource_views.ressources_par_programmation, name='ressources_par_programmation'),

    # -----------------------------------
    # Programmation des cours
    # -----------------------------------
    path('programmation/', programmation_views.programmation_by_class, name='programmation_by_class'),
    path('programmation/classe/<int:class_id>/', programmation_views.programmation_class_detail, name='programmation_class_detail'),
    path('programmation/creer/classe/<int:class_id>/', programmation_views.programmation_create_for_class, name='programmation_create_for_class'),
    path('programmation/modifier/<int:pk>/', programmation_views.programmation_update, name='programmation_update'),
    path('programmation/supprimer/<int:pk>/', programmation_views.programmation_delete, name='programmation_delete'),
    path('programmation/archives/', programmation_views.programmation_archives, name='programmation_archives'),
    path('programmation/restaurer/<int:pk>/', programmation_views.programmation_restore, name='programmation_restore'),
    path('switch-universite/', auth_views.switch_universite, name='switch_universite'),
    path('demandes/valider-multiple/', auth_views.valider_multiple_demandes, name='valider_multiple_demandes'),
    path('etudiants/toggle-actif/<int:pk>/', etudiant_views.toggle_etudiant_actif, name='toggle_etudiant_actif'),
    
    

    path('presence/selectionner-classe/', presence_views.selectionner_classe_presence, name='selectionner_classe_presence'),
    path('presence/classe/<int:classe_id>/programmations/', presence_views.programmations_par_classe, name='programmations_par_classe'),
    path('presence/marquer/<int:prog_id>/', presence_views.marquer_presence, name='marquer_presence'),
    path('presence/historique/', presence_views.historique_absences, name='historique_absences'),
    path('liste_presence/<int:prog_id>/', presence_views.liste_presence, name='liste_presence'),
    path('modifier-presence/', presence_views.modifier_presence, name='modifier_presence'),
    
    path('dashboard/', dashboard_views.dashboard, name='dashboard'),
 
    path('choisir-cours-projet/', projet_views.choisir_cours_projet, name='choisir_cours_projet'),
    path('filtrer-cours-ajax/', projet_views.filtrer_cours_ajax, name='filtrer_cours_ajax'),

    path('evaluations/', evaluation_views.evaluation_choose_course, name='evaluation_choose_course'),

        # 2️⃣ Liste des évaluations pour un cours choisi
    path('cours/<int:cours_id>/evaluations/', evaluation_views.evaluation_list, name='evaluation_list'),

        # 3️⃣ Création d'une évaluation pour un cours choisi
    path('cours/<int:cours_id>/evaluations/create/', evaluation_views.evaluation_create, name='evaluation_create'),

        # 4️⃣ Détails d'une évaluation (pour étudiant ou professeur)
    path('evaluation/<int:evaluation_id>/', evaluation_views.evaluation_detail, name='evaluation_detail'),

        # 5️⃣ Liste des questions d'une évaluation
    path('evaluation/<int:evaluation_id>/questions/', evaluation_views.question_list, name='question_list'),

        # 6️⃣ Création d'une question pour une évaluation
    path('evaluation/<int:evaluation_id>/questions/create/', evaluation_views.question_create, name='question_create'),
    path('evaluation/by-class/', evaluation_views.evaluation_by_class, name='evaluation_by_class'),
    path('evaluation/class/<int:class_id>/', evaluation_views.evaluation_class_detail, name='evaluation_class_detail'),
    path('evaluation/<int:evaluation_id>/questions/<int:question_id>/edit/', evaluation_views.question_edit, name='question_edit'),
    path('evaluation/<int:evaluation_id>/questions/<int:question_id>/delete/', evaluation_views.question_delete, name='question_delete'),
    # Gardez l'ancienne URL pour la compatibilité
    path('evaluation/course/<int:cours_id>/', evaluation_views.evaluation_list, name='evaluation_list'),

        # 7️⃣ Résultats d'une évaluation
    path('evaluation/<int:evaluation_id>/results/', evaluation_views.evaluation_results, name='evaluation_results'),

    path('evaluation/<int:evaluation_id>/toggle/', evaluation_views.evaluation_toggle_active, name='evaluation_toggle_active'),
    path('notes/classes/', notes_views.note_by_class, name='note_by_class'),
    path('notes/classe/<int:class_id>/', notes_views.note_class_detail, name='note_class_detail'),
    path('notes/cours/<int:cours_id>/', notes_views.note_classe, name='note_classe'),
    path('universites/<int:pk>/', universite_views.universite_detail, name='universite_detail'),
    path('annexe/<int:pk>/', annexe_views.annexe_detail, name='annexe_detail'),
    path('annee/<int:pk>/', annee_views.annee_detail, name='annee_detail'),
    path('filiere/<int:pk>/', filiere_views.filiere_detail, name='filiere_detail'),
    path('ressources/<int:pk>/', ressource_views.ressource_detail, name='ressource_detail'),
    path('classes/<int:pk>/', classe_views.classe_detail, name='classe_detail'),
    path('cours/<int:pk>/', cours_views.cours_detail, name='cours_detail'),  # Nouvelle URL
    path('programmations/<int:pk>/', programmation_views.programmation_detail, name='programmation_detail'),  # Nouvelle URL
    path('etudiant/<int:pk>/', etudiant_views.etudiant_detail, name='etudiant_detail'),

    # Keep existing direct course access for convenience
    path('notes/choisir-cours/', notes_views.note_choose_course, name='note_choose_course'),
    path('notes/', notes_views.note_choose_course, name='note_choose_course'),
    path('notes/<int:cours_id>/', notes_views.note_classe, name='note_classe'),
    path('notes/<int:cours_id>/modifier/', notes_views.modifier_notes_cours, name='modifier_notes_cours'),
    path('notes/<int:cours_id>/ajouter/', notes_views.ajouter_notes_cours, name='ajouter_notes_cours'),
    path('notes/<int:cours_id>/export/', notes_views.export_notes_csv, name='export_notes_csv'),
    path('notes/<int:cours_id>/import/', notes_views.import_notes_csv, name='import_notes_csv'),
    path('liste-notes/', notes_views.liste_notes, name='liste_notes'),
    path('mes-notes/', notes_views.mes_notes, name='mes_notes'),
    path('notes/<int:cours_id>/selectionner-calcul/', notes_views.selectionner_notes_calcul, name='selectionner_notes_calcul'),
    path('notes/<int:cours_id>/calculer-notes-classe/', notes_views.calculer_notes_classe, name='calculer_notes_classe'),
    path('notes/<int:cours_id>/calculer-note-examen/', notes_views.calculer_note_examen, name='calculer_note_examen'),
    path('notes/<int:cours_id>/calculer-moyenne/', notes_views.calculer_moyenne_generale, name='calculer_moyenne_generale'),
   
    
    # URLs spécifiques aux projets
    path('cours/<int:cours_id>/projets/', projet_views.liste_projets, name='liste_projets'),
    path('cours/<int:cours_id>/creer-projet/', projet_views.creer_projet, name='creer_projet'),
    path('projet/<int:projet_id>/ajouter-sujets/', projet_views.ajouter_sujets, name='ajouter_sujets'),
    path('projet/<int:projet_id>/gerer-sujets/', projet_views.gerer_sujets, name='gerer_sujets'),
    path('projet/<int:projet_id>/former-groupes/', projet_views.former_groupes, name='former_groupes'),
    path('projet/<int:projet_id>/gerer-groupes/', projet_views.gerer_groupes, name='gerer_groupes'),
    path('projet/<int:projet_id>/soumettre/', projet_views.soumettre_projet, name='soumettre_projet'),
    path('projet/<int:projet_id>/noter/', projet_views.noter_projets, name='noter_projets'),
    path('projet/<int:projet_id>/soumission-directe/', projet_views.creer_soumission_directe, name='creer_soumission_directe'),
    path('soumission/<int:soumission_id>/', projet_views.detail_soumission, name='detail_soumission'),  # <-- doit exister

    # Filtrage AJAX
    path('filtrer-cours-ajax/', projet_views.filtrer_cours_ajax, name='filtrer_cours_ajax'),
    
    # Vues pour la navigation par classe (similaires aux évaluations)
    path('choose-course/', projet_views.projet_choose_course, name='projet_choose_course'),
    path('by-class/', projet_views.projet_by_class, name='projet_by_class'),
    path('class/<int:class_id>/', projet_views.projet_class_detail, name='projet_class_detail'),
    path('mes-reclamations/', reclamation_views.mes_reclamations, name='mes_reclamations'),
    path('reclamation/<int:note_id>/', reclamation_views.faire_reclamation, name='faire_reclamation'),
    path('gerer-reclamations/', reclamation_views.gerer_reclamations, name='gerer_reclamations'),
    path('gerer-reclamations/<int:cours_id>/', reclamation_views.gerer_reclamations, name='gerer_reclamations_cours'),
    path('traiter-reclamation/<int:reclamation_id>/', reclamation_views.traiter_reclamation, name='traiter_reclamation'),
    path('detail-reclamation/<int:reclamation_id>/', reclamation_views.detail_reclamation, name='detail_reclamation'),
    path('projet/<int:projet_id>/creer-soumission-directe/',projet_views.creer_soumission_directe, name='creer_soumission_directe'),
    path('agenda/', evenement_views.agenda_calendrier, name='agenda_calendrier'),
    path('agenda/liste/', evenement_views.agenda_liste, name='agenda_liste'),
    path('agenda/ajouter/', evenement_views.ajouter_evenement, name='ajouter_evenement'),
    path('agenda/modifier/<int:evenement_id>/', evenement_views.modifier_evenement, name='modifier_evenement'),
    path('agenda/supprimer/<int:evenement_id>/', evenement_views.supprimer_evenement, name='supprimer_evenement'),
    path('agenda/json/', evenement_views.evenements_json, name='evenements_json'),
    path('api/universite/<int:universite_id>/annees/', auth_views.get_annees_by_universite, name='api_annees_universite'),
    path('switch-annexe/', auth_views.switch_annexe, name='switch_annexe'),
    path('api/universite/<int:universite_id>/annexes/', auth_views.get_annexes_by_universite, name='api_annexes_universite'),
     path('messagerie/', messagerie_views.boite_reception, name='boite_reception'),
    path('messagerie/envoyer/', messagerie_views.envoyer_message, name='envoyer_message'),
    path('get-annexes/<int:universite_id>/', auth_views.get_annexes_by_universite, name='get_annexes_by_universite'),
    path('messagerie/envoyes/', messagerie_views.messages_envoyes, name='messages_envoyes'),
    path('messagerie/<int:message_id>/', messagerie_views.lire_message, name='lire_message'),
    path('messagerie/<int:message_id>/repondre/', messagerie_views.repondre_message, name='repondre_message'),
    path('messagerie/<int:message_id>/supprimer/', messagerie_views.supprimer_message, name='supprimer_message'),
    path('messagerie/piece-jointe/<int:piece_jointe_id>/', messagerie_views.telecharger_piece_jointe, name='telecharger_piece_jointe'),
     path('etudiant/designer-responsable/<int:etudiant_id>/', etudiant_views.designer_responsable, name='designer_responsable'),
    path('etudiant/retirer-responsable/<int:classe_id>/', etudiant_views.retirer_responsable, name='retirer_responsable'),
    path('migrer-responsables/', etudiant_views.migrer_responsables, name='migrer_responsables'),
    path('nettoyer-responsables/', etudiant_views.nettoyer_session_responsables, name='nettoyer_responsables'),
]