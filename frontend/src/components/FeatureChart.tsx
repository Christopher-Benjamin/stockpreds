import type { ModelInfo } from "../api";
import { featureName, pct } from "../format";

export function FeatureChart({ model }: { model: ModelInfo }) {
  const items = model.feature_importances;
  const max = Math.max(...items.map((f) => f.importance));
  return (
    <section className="card" aria-labelledby="features-title">
      <h3 id="features-title">What the model looks at most</h3>
      <p className="card-note">
        Top {items.length} features by random-forest importance: how much each one reduces prediction error across the trees
      </p>
      <div className="bars" role="list">
        {items.map((f) => (
          <div role="listitem" key={f.feature} style={{ display: "contents" }}>
            <div className="bar-label">{featureName(f.feature)}</div>
            <div className="bar-track" tabIndex={0}
                 title={`${featureName(f.feature)} (${f.feature}): ${pct(f.importance)} importance`}
                 aria-label={`${featureName(f.feature)}: ${pct(f.importance)}`}>
              {/* Leave room at the end of the longest bar for its value label */}
              <div className="bar" style={{ width: `calc((100% - 48px) * ${f.importance / max})` }} />
              <span className="bar-value">{pct(f.importance)}</span>
            </div>
          </div>
        ))}
      </div>
      <p className="card-note" style={{ margin: "12px 0 0" }}>
        Importances are spread thinly: no single feature dominates, which is typical when the
        signal is weak.
      </p>
    </section>
  );
}
