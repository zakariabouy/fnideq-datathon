#!/bin/zsh
# Relance de toutes les analyses qui alimentent le rapport, dans la copie isolée.
# Usage : tests/relancer_analyses.sh <worktree> <python>, puis
#   python tests/comparer_tables.py <worktree> <dépôt>
# Les étapes de collecte (Earth Engine, téléchargements) ne sont pas relancées.
W=${1:?copie isolée du dépôt (git worktree)}
PY=${2:?python de la venv de référence}
L=$W/_logs; mkdir -p $L; cd $W
export MPLBACKEND=Agg PYTHONHASHSEED=0
run() { local nom=$1; shift; local t0=$(date +%s)
  if $PY -m "$@" > $L/$nom.log 2>&1; then echo "OK   $nom ($(( $(date +%s)-t0 ))s)"; else echo "FAIL $nom ($(( $(date +%s)-t0 ))s)"; fi; }
echo "== A : indices"
run donneuses_elargies src.collect.donneuses_elargies
for j in base elargi pop pop_elargi bm_gee bm_gee_brut bm_gee_elargi enclaves bam blackmarble; do run indice_$j src.indicator.indice --jeu $j; done
run indice_bam src.indicator.indice_bam
run indice_bam_elargi src.indicator.indice_bam --jeu elargi
run clean_comptes src.clean.comptes_regionaux
run clean_bam_comptes src.clean.bam_comptes
run hcp_elargi src.collect.hcp --jeu elargi
run kalman src.indicator.kalman
run kalman_elargi src.indicator.kalman --jeu elargi
echo "== B : contrôles synthétiques (en parallèle)"
run sc_elargi src.causal.controle_synthetique --donneuses elargies &
run sc_juin src.causal.controle_synthetique --donneuses elargies --sans-mois 6 &
run sc_ete src.causal.controle_synthetique --donneuses elargies --sans-mois 6 7 8 9 &
run sc_fin2026 src.causal.controle_synthetique --donneuses elargies --fin 2026Q2 &
run sc_fin2022 src.causal.controle_synthetique --donneuses elargies --fin 2022Q3 &
run sc_fin2020 src.causal.controle_synthetique --donneuses elargies --fin 2020Q1 &
run sc_sans_ah src.causal.controle_synthetique --donneuses elargies --exclure "Ain Harrouda" &
run sc_bam_depots src.causal.controle_synthetique --indicateur bam_depots &
wait
run sc_bam_depots_elargi src.causal.controle_synthetique --indicateur bam_depots_elargi &
run sc_kalman src.causal.controle_synthetique --indicateur kalman &
run sc_kalman_elargi src.causal.controle_synthetique --indicateur kalman_elargi &
run sc_bm_gee_elargi src.causal.controle_synthetique --indicateur bm_gee_elargi &
run sc_pop_elargi src.causal.controle_synthetique --indicateur pop_elargi &
run sc_base src.causal.controle_synthetique &
run sc_bm_gee src.causal.controle_synthetique --indicateur bm_gee &
run sc_blackmarble src.causal.controle_synthetique --indicateur blackmarble &
wait
echo "== C : analyses en aval"
for m in did halo h4 rupture_quotidienne melilla depots_residents radar presence proximite bati bati_esri emploi_rgph chomage_2024 sebta_commerce elasticite_regionale concordance; do run $m src.causal.$m & done
run validation src.indicator.validation &
run viz_sebta src.viz.sebta &
run viz_cee src.viz.cee_communes &
wait
run equivalent_pib src.causal.equivalent_pib
echo "== fin"
