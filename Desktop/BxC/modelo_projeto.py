import pandas as pd
import numpy as np
import xgboost as xgb
import optuna
from optuna.samplers import TPESampler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from tqdm import tqdm # Para uma barra de progresso amigável
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.utils import resample
import joblib


# Carregar os dois datasets e adicionar coluna loja_id
loja1 = pd.read_csv('datasets/Loja1_processado.csv')
loja1['loja_id'] = 1
loja2 = pd.read_csv('datasets/Loja2_processado.csv')
loja2['loja_id'] = 2

# Harmonizar colunas (remover duplicatas e alinhar nomes)
loja1 = loja1.loc[:,~loja1.columns.duplicated()]
loja2 = loja2.loc[:,~loja2.columns.duplicated()]

# Alinhar colunas
common_cols = [col for col in loja1.columns if col in loja2.columns]
loja1 = loja1[common_cols]
loja2 = loja2[common_cols]

# Concatenar os dois dataframes
entrada = pd.concat([loja1, loja2], ignore_index=True)

entrada.columns

### SELEÇÂO DE VARIAVEIS

##>>>>>>MODIFUICAÇÔES NA ENTRADA<<<<<<

#>>>>>> SELEÇÂO de FEATURES


# Adicionar loja_id como feature
df=entrada[['valores','temp_max','temp_media','umid_mediana',
    'rad_max',
     'dia_semana_num','feriado',
     'day_of_year', 'mes', 'trimestre', 'Chuva_aberta', 'loja_id']]


df['dia_semana_num'] = df['dia_semana_num'].astype('category')
df['feriado'] = df['feriado'].astype('category')
df['trimestre'] = df['trimestre'].astype('category')
df['mes'] = df['mes'].astype('category')
df['loja_id'] = df['loja_id'].astype('category')


numeric_features = ['temp_max','temp_media','umid_mediana','rad_max',
    'day_of_year', 'Chuva_aberta']
categorical_features = ['dia_semana_num','feriado','trimestre','mes','loja_id']

df.describe()

# --- FASE 0: PREPARAÇÃO INICIAL ---
seed = 42

# Remoção de NA da variável alvo
df.dropna(subset=['valores'], inplace=True)

# Definir variáveis do modelo
X = df.drop('valores', axis=1)
y = df['valores']

# Definição do pré-processador
numeric_transformer = Pipeline(steps=[('scaler', StandardScaler())])
categorical_transformer = Pipeline(steps=[('onehot', OneHotEncoder(handle_unknown='ignore'))])

preprocessor = ColumnTransformer(
    transformers=[
        ('num', numeric_transformer, numeric_features),
        ('cat', categorical_transformer, categorical_features)])

# --- FASE 1: OTIMIZAÇÃO DE HIPERPARÂMETROS COM OPTUNA ---
print("--- FASE 1: Otimização de Hiperparâmetros ---")

# Divisão única apenas para a fase de otimização
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=25)

def objective(trial):
    params = {
        'objective': 'reg:squarederror',
        'eval_metric': 'mae',
        'n_estimators': trial.suggest_int('n_estimators', 100, 1000),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.3, log=True),
        'max_depth': trial.suggest_int('max_depth', 3, 9),
        'subsample': trial.suggest_float('subsample', 0.7, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.7, 1.0),
        'gamma': trial.suggest_float('gamma', 1e-8, 1.0, log=True),
    }
    model_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', xgb.XGBRegressor(random_state=seed, **params))
    ])
    score = cross_val_score(model_pipeline, X_train, y_train, cv=5, scoring='neg_mean_absolute_error', n_jobs=-1)
    return score.mean()

study = optuna.create_study(direction='maximize', sampler=TPESampler(seed=seed))
study.optimize(objective, n_trials=50) # Mantenha um número razoável de trials

best_params = study.best_params
print(f"\nMelhores Hiperparâmetros encontrados: {best_params}")


# --- FASE 2: AVALIAÇÃO ROBUSTA COM BOOTSTRAP ---
print("\n--- FASE 2: Avaliação Robusta com Bootstrap  ---")

n_bootstrap_iterations = 100
n_samples = len(df)
indices = np.arange(n_samples) # Array de 0 a n-1

mae_scores, rmse_scores, r2_scores = [], [], []

for i in tqdm(range(n_bootstrap_iterations), desc="Executando Bootstrap "):
    iteration_seed = seed + i

    # Ele realiza a amostragem com reposição e estratificada de uma só vez.
    in_bag_indices = resample(
        indices,                # Amostrar a partir dos índices
        replace=True,           # Bootstrap (amostragem com reposição)
        n_samples=n_samples,  # O tamanho da amostra de bootstrap é o mesmo do original
      random_state=iteration_seed
    )

    # Out-of-Bag
    out_of_bag_indices = np.setdiff1d(indices, np.unique(in_bag_indices))

    if len(out_of_bag_indices) == 0:
        continue

    X_train_boot, y_train_boot = X.iloc[in_bag_indices], y.iloc[in_bag_indices]
    X_test_boot, y_test_boot = X.iloc[out_of_bag_indices], y.iloc[out_of_bag_indices]

    # O resto do loop (treino, predição, armazenamento de métricas) é idêntico
    model_pipeline_boot = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', xgb.XGBRegressor(random_state=seed, **best_params))
    ])

    model_pipeline_boot.fit(X_train_boot, y_train_boot)
    y_pred_boot = model_pipeline_boot.predict(X_test_boot)

    mae_scores.append(mean_absolute_error(y_test_boot, y_pred_boot))
    rmse_scores.append(np.sqrt(mean_squared_error(y_test_boot, y_pred_boot)))
    r2_scores.append(r2_score(y_test_boot, y_pred_boot))


# --- FASE 3: ANÁLISE DOS RESULTADOS DO BOOTSTRAP ---
print("\n--- FASE 3: Análise dos Resultados do Bootstrap ---")

# Calculando estatísticas das métricas
mean_mae = np.mean(mae_scores)
std_mae = np.std(mae_scores)
mean_r2 = np.mean(r2_scores)
std_r2 = np.std(r2_scores)

# Calculando o Intervalo de Confiança de 95%
# Pegamos os percentis 2.5 e 97.5 da distribuição das métricas
confidence_interval_mae = np.percentile(mae_scores, [2.5, 97.5])
confidence_interval_r2 = np.percentile(r2_scores, [2.5, 97.5])

print("-" * 50)
print(f"Análise baseada em {len(mae_scores)} iterações de Bootstrap")
print("-" * 50)
print(f"Erro Absoluto Médio (MAE):")
print(f"  - Média: {mean_mae:.2f}")
print(f"  - Desvio Padrão: {std_mae:.2f}")
print(f"  - Intervalo de Confiança (95%): [{confidence_interval_mae[0]:.2f}, {confidence_interval_mae[1]:.2f}]")
print("-" * 50)
print(f"Coeficiente de Determinação (R²):")
print(f"  - Média: {mean_r2:.2f}")
print(f"  - Desvio Padrão: {std_r2:.2f}")
print(f"  - Intervalo de Confiança (95%): [{confidence_interval_r2[0]:.2f}, {confidence_interval_r2[1]:.2f}]")
print("-" * 50)


# Visualização da distribuição da métrica MAE
plt.figure(figsize=(10, 6))
sns.histplot(mae_scores, bins=20, kde=True)
plt.axvline(mean_mae, color='red', linestyle='--', label=f'Média MAE: {mean_mae:.2f}')
plt.axvline(confidence_interval_mae[0], color='green', linestyle=':', label='IC 95%')
plt.axvline(confidence_interval_mae[1], color='green', linestyle=':', label='IC 95%')
plt.title('Distribuição do MAE das Amostras de Bootstrap')
plt.xlabel('Mean Absolute Error (MAE)')
plt.ylabel('Frequência')
plt.legend()
plt.grid(True)
plt.show()

# Visualização da distribuição da métrica MAE
plt.figure(figsize=(10, 6))
sns.histplot(r2_scores, bins=20, kde=True)
plt.axvline(mean_r2, color='red', linestyle='--', label=f'Média R²: {mean_r2:.2f}')
plt.axvline(confidence_interval_r2[0], color='green', linestyle=':', label='IC 95%')
plt.axvline(confidence_interval_r2[1], color='green', linestyle=':', label='IC 95%')
plt.title('Distribuição do R² das Amostras de Bootstrap')
plt.xlabel('Coeficiente de Determinação (R²)')
plt.ylabel('Frequência')
plt.legend()
plt.grid(True)
plt.show()
