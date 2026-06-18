import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="BCLL",
    page_icon="data/logo.svg",  # Replace with the path to your image
)
st.logo("data/logo.svg")

st.markdown(
    """
    <style>
    /* Target all page links consistently */
    div[data-testid="stPageLink"] a {
        font-size: 18px !important;
        line-height: 1.4 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("🔬 Chronic Lymphocytic Leukemia Unsupervised Risk Stratification")

st.markdown("""
This website implements the classifier described in [[1]](https://doi.org/10.1182/blood-2022-159981) for patient 
risk stratification in B-cell chronic lymphocytic leukemia (CLL), 
focusing on Time to First Treatment (TTFT). The model is based 
on the following routinely collected clinical data:

- IGHV gene mutational status, reported as percentage of mutations.
- Trisomy of Chromosome 12 (by FISH), reported as percentage of nuclei with abnormal signal.
- Deletion of Chromosome 11 (by FISH), reported as percentage of nuclei with abnormal signal.
- Deletion of Chromosome 13 (by FISH), reported as percentage of nuclei with abnormal signal.
- CD38 expression detected by flow cytometry, reported as percentage of positive cells.
- CD49d expression detected by flow cytometry, reported as percentage of positive cells.
- Mutational status of TP53, reported as VAF (Variant Allele Fraction).

""")

st.page_link(
    "pages/1_Classify_Patients.py",
    label="Go to patient classification.",
    icon="📊"
)
st.page_link(
    "pages/2_Batch_Input.py",
    label="Go to batch classification.",
    icon="📦"
)

st.subheader("Advice")
st.markdown(
    """
    - This tool was specifically designed for early-stage CLL; not applicable for advanced disease stages.
    - Patients with a low treatment risk may be considered for regular monitoring ("watch and wait" approach).
    - A greater risk of treatment may suggest a need for strict monitoring.
    - While CLL biological features may remain stable, it is important to periodically re-evaluate the patient's clinical status.
    - Evaluation of a CLL patient status should consider other prognostic markers and risk stratification through validated
      scores such as IPS-E (for asymptomatic CLL) and CLL-IPI according to WHO guidelines.
    """
)

st.subheader("How is it calculated?")
st.image("data/decision_tree_new.png", width=500)

st.markdown("""
    For more information, please refer to the accompanying paper.
""")


st.subheader("References")

st.markdown(
    " \
    1. An Unsupervised Machine Learning Method Stratifies Chronic \
    Lymphocytic Leukemia Patients in Novel Categories with \
    Different Risk of Early Treatment. \
    _Francesca Cuturello, Federico Pozzo, Edith Natalia Villegas Garcia et. Al._ \
    _(Blood, 2022)._  \
    [https://doi.org/10.1182/blood-2022-159981](https://doi.org/10.1182/blood-2022-159981) \
    "
)
