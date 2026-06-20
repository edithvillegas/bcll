import streamlit as st

st.set_page_config(
    page_title="BCLL",
    page_icon="data/logo.svg",  # Replace with the path to your image
)
st.logo("data/logo.svg")

st.title("Pseudocode for the Analysis")

st.markdown(
"""
The pseudocode below summarizes the clustering workflow used to identify patient 
subgroups and derive an interpretable prediction algorithm. The process combines 
unsupervised machine learning with rule extraction to generate clinically 
meaningful clusters and a simplified classification algorithm.

**1. Determine Optimal Cluster Count (k)**
Bootstrap resampling and silhouette analysis are used to evaluate different 
numbers of clusters. The optimal value of *k* is selected as the one that maximizes
the average silhouette score across bootstrap iterations.

**2. Spectral Clustering**
Using the selected number of clusters, spectral clustering is applied to the 
standardized clinical feature matrix to assign patients to clusters and compute 
cluster centroids.

**3. Extract Hierarchical Cutoff Rules**
For each cluster, the most representative clinical feature is identified from 
the cluster centroid profile. Feature-specific thresholds are then derived to 
create a hierarchical set of decision rules that characterize each cluster.

**4. Prediction Engine**
The extracted cutoff rules are used to classify new patients. Features are 
evaluated in hierarchical order, and the first rule satisfied determines 
the predicted cluster assignment.

```
# =================================================================
# 1. DETERMINE OPTIMAL CLUSTER COUNT (k) via SILHOUETTE
# =================================================================
FUNCTION analyze_patient_clusters(patient_dataset, clinical_features):
FOR EACH candidate_k IN range(3, 13):
FOR EACH bootstrap_iteration:
bootstrapped_sample = random_subsample_with_replacement(patient_dataset)
scaled_bootstrap_sample = standard_scale(bootstrapped_sample[clinical_features])
cluster_labels =
SpectralClustering(n_clusters=candidate_k).fit_predict(scaled_bootstrap_sample)
silhouette_scores[candidate_k].append(silhouette_score(scaled_bootstrap_sample,
cluster_labels))
optimal_k = argmax(mean(silhouette_scores)) # Pick k with highest average silhouette
score

# =================================================================
# 2. SPECTRAL CLUSTERING
# =================================================================
scaled_full_dataset = standard_scale(patient_dataset[clinical_features])
patient_dataset['cluster'] =
SpectralClustering(n_clusters=optimal_k).fit_predict(scaled_full_dataset)
cluster_centroids = compute_cluster_means(scaled_full_dataset, patient_dataset['cluster'])

# =================================================================
# 3. EXTRACT HIERARCHICAL CUTOFF RULES
# =================================================================
# Identify key feature per cluster
FOR EACH cluster_id IN 1..optimal_k:
representative_feature[cluster_id] = argmax(cluster_centroids[cluster_id]) # Feature
with max average value
max_centroid_value[cluster_id] = max(cluster_centroids[cluster_id])
priority_ranked_clusters = sort_descending(list_of_all_clusters, by=max_centroid_value)
# Calculate filtering thresholds
FOR EACH cluster_id IN priority_ranked_clusters:
cluster_specific_patients = original_patient_dataset[original_patient_dataset['cluster'] ==
cluster_id]
distance_from_feature_median =
cluster_specific_patients[representative_feature[cluster_id]] -
median(cluster_specific_patients[representative_feature[cluster_id]])
cutoff_threshold_rules[cluster_id] =
round(min(filtered_patients[representative_feature[cluster_id]]))

# =================================================================
# 4. PREDICTION ENGINE (CALCULATOR)
# =================================================================
DEFINE predict(new_patient, cutoff_threshold_rules, priority_ranked_clusters):
FOR EACH cluster_id IN priority_ranked_clusters:
target_feature = representative_feature[cluster_id]
minimum_threshold = cutoff_threshold_rules[cluster_id]
IF new_patient[target_feature] >= minimum_threshold:
RETURN cluster_id
```

"""
)