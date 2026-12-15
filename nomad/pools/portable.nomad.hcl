# Groupe de machines (node pool) à part pour le portable : il ne reçoit que les jobs qui le visent.
# Créer : nomad node pool apply nomad/pools/portable.nomad.hcl
node_pool "portable" {
  description = "Portable : calcule seulement branché sur le secteur, priorité basse"
}
