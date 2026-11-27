/**
 * Utility formatting helpers for EduPredict AI
 */

export function formatAlgorithmName(name) {
  if (!name) return 'Standard Model';
  const clean = String(name).trim();
  
  const map = {
    'LogisticRegression': 'Logistic Regression',
    'Logistic_Regression': 'Logistic Regression',
    'logistic_regression': 'Logistic Regression',
    'RandomForest': 'Random Forest',
    'RandomForestClassifier': 'Random Forest',
    'random_forest': 'Random Forest',
    'DecisionTree': 'Decision Tree',
    'DecisionTreeClassifier': 'Decision Tree',
    'decision_tree': 'Decision Tree',
    'GradientBoosting': 'Gradient Boosting',
    'GradientBoostingClassifier': 'Gradient Boosting',
    'SVM': 'Support Vector Machine',
    'SVC': 'Support Vector Classifier',
    'KNN': 'K-Nearest Neighbors',
    'KNeighborsClassifier': 'K-Nearest Neighbors'
  };

  if (map[clean]) return map[clean];

  // Insert space before uppercase letters if PascalCase
  return clean.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/_/g, ' ');
}

export function formatDate(dateInput, includeTime = false) {
  if (!dateInput) return '—';
  try {
    const d = new Date(dateInput);
    if (isNaN(d.getTime())) return String(dateInput);

    const options = {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      ...(includeTime ? { hour: '2-digit', minute: '2-digit' } : {})
    };
    return d.toLocaleDateString('en-US', options);
  } catch {
    return String(dateInput);
  }
}

export function getDifficultyBadgeClasses(difficulty) {
  switch (String(difficulty || '').toLowerCase()) {
    case 'high':
      return 'bg-red-500/10 text-red-400 border border-red-500/30';
    case 'moderate':
    case 'medium':
      return 'bg-amber-500/10 text-amber-400 border border-amber-500/30';
    case 'low':
      return 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30';
    default:
      return 'bg-forest-500/10 text-forest-500 dark:text-forest-400 border border-forest-500/30';
  }
}

export function getDifficultyLabel(difficulty) {
  switch (String(difficulty || '').toLowerCase()) {
    case 'high':
      return 'High Difficulty';
    case 'moderate':
    case 'medium':
      return 'Moderate Difficulty';
    case 'low':
      return 'Low Difficulty';
    default:
      return 'Evaluated';
  }
}

