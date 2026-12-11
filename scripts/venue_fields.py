"""Primary venue scopes, independent of individual AI application papers.

AI for Science is reserved for explicitly scoped workshops/special tracks;
biomedical venues are classified by their own disciplines.
"""
VENUE_FIELDS = {
    'AAAI':'AI', 'IJCAI':'AI',
    'EMBC':'BiomedicalEngineering', 'BHI':'BiomedicalEngineering',
    'ISBI':'BiomedicalImaging', 'MICCAI':'BiomedicalImaging',
    'BCI Meeting':'BCI', 'Winter BCI':'BCI',
    'SfN':'Neuroscience', 'OHBM':'Neuroscience',
    'COSYNE':'ComputationalNeuroscience', 'CNS*':'ComputationalNeuroscience',
    'CCN':'ComputationalNeuroscience', 'Brain & Body FM':'ComputationalNeuroscience',
}
