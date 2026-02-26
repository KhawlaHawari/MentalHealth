from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="talk")

BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)

mental_path = BASE_DIR / "mental_health_dataset.csv"
burnout_path = BASE_DIR / "burnout" / "train.csv"
recovery_path = BASE_DIR / "recovery" / "recovery_dataset.csv"
importance_path = BASE_DIR / "feature_importance.csv"

if not mental_path.exists():
    raise FileNotFoundError(f"Dataset introuvable: {mental_path}")
if not burnout_path.exists():
    raise FileNotFoundError(f"Dataset introuvable: {burnout_path}")
if not recovery_path.exists():
    raise FileNotFoundError(f"Dataset introuvable: {recovery_path}")

mental_df = pd.read_csv(mental_path)
burnout_df = pd.read_csv(burnout_path)
recovery_df = pd.read_csv(recovery_path)

# ==================== EDA SANTÉ MENTALE ====================
risk_order = ["Low", "Medium", "High"]
risk_fr_map = {"Low": "Faible", "Medium": "Moyen", "High": "Élevé"}
mental_df["mental_health_risk"] = pd.Categorical(
    mental_df["mental_health_risk"], categories=risk_order, ordered=True
)
mental_df["risk_fr"] = mental_df["mental_health_risk"].map(risk_fr_map)

plt.figure(figsize=(10, 6))
ax = sns.countplot(
    data=mental_df,
    x="risk_fr",
    order=["Faible", "Moyen", "Élevé"],
    palette=["#4CAF50", "#FF9800", "#F44336"],
)
plt.title("Distribution des classes de risque", pad=16)
plt.xlabel("Niveau de risque")
plt.ylabel("Nombre d'échantillons")
for p in ax.patches:
    ax.annotate(
        f"{int(p.get_height())}",
        (p.get_x() + p.get_width() / 2, p.get_height()),
        ha="center",
        va="bottom",
        fontsize=11,
    )
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_distribution_risque.png", dpi=300)
plt.close()

corr_df = mental_df.copy()
risk_num_map = {"Low": 1, "Medium": 2, "High": 0}
corr_df["risk_encoded"] = corr_df["mental_health_risk"].map(risk_num_map)

mh_numeric_cols = [
    "age",
    "stress_level",
    "sleep_hours",
    "physical_activity_days",
    "depression_score",
    "anxiety_score",
    "social_support_score",
    "productivity_score",
    "risk_encoded",
]
corr = corr_df[mh_numeric_cols].corr()
plt.figure(figsize=(12, 9))
sns.heatmap(
    corr,
    cmap="RdBu_r",
    center=0,
    annot=True,
    fmt=".2f",
    square=True,
    cbar_kws={"shrink": 0.8},
)
plt.title("Carte de corrélation des variables clés", pad=16)
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_correlation_heatmap.png", dpi=300)
plt.close()

fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=False)
sns.boxplot(
    data=mental_df,
    x="risk_fr",
    y="depression_score",
    order=["Faible", "Moyen", "Élevé"],
    palette=["#4CAF50", "#FF9800", "#F44336"],
    ax=axes[0],
)
axes[0].set_title("Score de dépression par niveau de risque")
axes[0].set_xlabel("Niveau de risque")
axes[0].set_ylabel("Score de dépression")

sns.boxplot(
    data=mental_df,
    x="risk_fr",
    y="anxiety_score",
    order=["Faible", "Moyen", "Élevé"],
    palette=["#4CAF50", "#FF9800", "#F44336"],
    ax=axes[1],
)
axes[1].set_title("Score d'anxiété par niveau de risque")
axes[1].set_xlabel("Niveau de risque")
axes[1].set_ylabel("Score d'anxiété")
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_distributions_depression_anxiete.png", dpi=300)
plt.close()

if importance_path.exists():
    fi_df = pd.read_csv(importance_path).sort_values("Importance", ascending=False).head(10)
    fi_df["Feature"] = fi_df["Feature"].str.replace("_", " ").str.title()
    plt.figure(figsize=(10, 7))
    sns.barplot(data=fi_df, y="Feature", x="Importance", palette="viridis")
    plt.title("Top 10 variables importantes (Random Forest)", pad=16)
    plt.xlabel("Importance")
    plt.ylabel("Variables")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "eda_feature_importance_rf.png", dpi=300)
    plt.close()

# ==================== EDA ÉPUISEMENT ====================
burnout_plot_df = burnout_df.copy()
burnout_plot_df["Burn Rate"] = pd.to_numeric(burnout_plot_df["Burn Rate"], errors="coerce")
burnout_plot_df["Mental Fatigue Score"] = pd.to_numeric(
    burnout_plot_df["Mental Fatigue Score"], errors="coerce"
)
burnout_plot_df["Resource Allocation"] = pd.to_numeric(
    burnout_plot_df["Resource Allocation"], errors="coerce"
)
burnout_plot_df["Designation"] = pd.to_numeric(burnout_plot_df["Designation"], errors="coerce")

plt.figure(figsize=(12, 6))
missing_pct = burnout_plot_df.isna().mean().sort_values(ascending=False) * 100
missing_pct = missing_pct[missing_pct > 0]
if not missing_pct.empty:
    sns.barplot(x=missing_pct.index, y=missing_pct.values, color="#FF9800")
    plt.xticks(rotation=35, ha="right")
    plt.ylabel("\% de valeurs manquantes")
    plt.title("Valeurs manquantes par variable (burnout)", pad=16)
else:
    plt.text(0.5, 0.5, "Aucune valeur manquante", ha="center", va="center", fontsize=14)
    plt.axis("off")
    plt.title("Valeurs manquantes par variable (burnout)", pad=16)
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_burnout_valeurs_manquantes.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))
sns.histplot(burnout_plot_df["Burn Rate"].dropna(), bins=40, kde=True, color="#3F51B5")
plt.title("Distribution du Burn Rate", pad=16)
plt.xlabel("Burn Rate")
plt.ylabel("Fréquence")
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_burnout_distribution_burnrate.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))
sns.boxplot(
    data=burnout_plot_df.dropna(subset=["Company Type", "Burn Rate"]),
    x="Company Type",
    y="Burn Rate",
    palette="Set2",
)
plt.title("Burn Rate par type d'entreprise", pad=16)
plt.xlabel("Type d'entreprise")
plt.ylabel("Burn Rate")
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_burnout_burnrate_companytype.png", dpi=300)
plt.close()

burnout_corr_cols = ["Designation", "Resource Allocation", "Mental Fatigue Score", "Burn Rate"]
burnout_corr = burnout_plot_df[burnout_corr_cols].corr()
plt.figure(figsize=(8, 6))
sns.heatmap(burnout_corr, cmap="RdBu_r", center=0, annot=True, fmt=".2f", square=True)
plt.title("Corrélations clés - dataset burnout", pad=16)
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_burnout_correlation_heatmap.png", dpi=300)
plt.close()

# ==================== EDA RÉCUPÉRATION ====================
recovery_plot_df = recovery_df.copy()
recovery_plot_df["recovery_days"] = pd.to_numeric(recovery_plot_df["recovery_days"], errors="coerce")
recovery_plot_df["Burn Rate"] = pd.to_numeric(recovery_plot_df["Burn Rate"], errors="coerce")
recovery_plot_df["Mental Fatigue Score"] = pd.to_numeric(
    recovery_plot_df["Mental Fatigue Score"], errors="coerce"
)
recovery_plot_df["Resource Allocation"] = pd.to_numeric(
    recovery_plot_df["Resource Allocation"], errors="coerce"
)
recovery_plot_df["tenure_days"] = pd.to_numeric(recovery_plot_df["tenure_days"], errors="coerce")
recovery_plot_df["productivity_baseline"] = pd.to_numeric(
    recovery_plot_df["productivity_baseline"], errors="coerce"
)

bucket_order = ["fast", "medium", "slow"]
bucket_fr = {"fast": "Rapide", "medium": "Moyen", "slow": "Lent"}
recovery_plot_df["recovery_bucket"] = pd.Categorical(
    recovery_plot_df["recovery_bucket"], categories=bucket_order, ordered=True
)
recovery_plot_df["recovery_bucket_fr"] = recovery_plot_df["recovery_bucket"].map(bucket_fr)

plt.figure(figsize=(10, 6))
ax = sns.countplot(
    data=recovery_plot_df,
    x="recovery_bucket_fr",
    order=["Rapide", "Moyen", "Lent"],
    palette=["#4CAF50", "#FF9800", "#F44336"],
)
plt.title("Distribution des classes de récupération", pad=16)
plt.xlabel("Classe de récupération")
plt.ylabel("Nombre d'échantillons")
for p in ax.patches:
    ax.annotate(
        f"{int(p.get_height())}",
        (p.get_x() + p.get_width() / 2, p.get_height()),
        ha="center",
        va="bottom",
        fontsize=10,
    )
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_recovery_distribution_bucket.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))
sns.histplot(recovery_plot_df["recovery_days"].dropna(), bins=35, kde=True, color="#009688")
plt.title("Distribution des jours de récupération", pad=16)
plt.xlabel("Jours de récupération")
plt.ylabel("Fréquence")
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_recovery_distribution_days.png", dpi=300)
plt.close()

plt.figure(figsize=(10, 6))
sns.boxplot(
    data=recovery_plot_df.dropna(subset=["recovery_bucket_fr", "recovery_days"]),
    x="recovery_bucket_fr",
    y="recovery_days",
    order=["Rapide", "Moyen", "Lent"],
    palette=["#4CAF50", "#FF9800", "#F44336"],
)
plt.title("Jours de récupération par classe", pad=16)
plt.xlabel("Classe de récupération")
plt.ylabel("Jours de récupération")
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_recovery_boxplot_bucket_days.png", dpi=300)
plt.close()

recovery_corr_cols = [
    "Burn Rate",
    "Mental Fatigue Score",
    "Resource Allocation",
    "tenure_days",
    "productivity_baseline",
    "recovery_days",
]
recovery_corr = recovery_plot_df[recovery_corr_cols].corr()
plt.figure(figsize=(9, 7))
sns.heatmap(recovery_corr, cmap="RdBu_r", center=0, annot=True, fmt=".2f", square=True)
plt.title("Corrélations clés - dataset recovery", pad=16)
plt.tight_layout()
plt.savefig(FIG_DIR / "eda_recovery_correlation_heatmap.png", dpi=300)
plt.close()

print("Figures EDA générées dans:", FIG_DIR)
