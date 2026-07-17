import { useEffect, useState } from "react";
import PulseHeader from "./components/PulseHeader.jsx";
import SymptomPicker from "./components/SymptomPicker.jsx";
import ResultPanel from "./components/ResultPanel.jsx";
import { fetchSymptoms, fetchCities, predict } from "./api.js";
import "./App.css";

export default function App() {
  const [symptoms, setSymptoms] = useState([]);
  const [cities, setCities] = useState([]);
  const [selected, setSelected] = useState([]);
  const [city, setCity] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    Promise.all([fetchSymptoms(), fetchCities()])
      .then(([symptomData, cityData]) => {
        setSymptoms(symptomData);
        setCities(cityData);
      })
      .catch((e) => setLoadError(e.message));
  }, []);

  function toggleSymptom(key) {
    setSelected((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  }

  function removeSymptom(key) {
    setSelected((prev) => prev.filter((k) => k !== key));
  }

  async function runDiagnosis() {
    setLoading(true);
    setError(null);
    try {
      const res = await predict(selected, city);
      setResult(res);
    } catch (e) {
      setError(e.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <div className="chart-header">
        <div className="chart-header__titles">
          <div className="chart-header__mark">Symptom Chart</div>
          <h1 className="chart-header__title">Disease Diagnosis System</h1>
        </div>
        <PulseHeader confidence={result?.confidence ?? null} />
        {result && (
          <div className="pulse-readout">
            {(result.confidence * 100).toFixed(0)}%<small>confidence</small>
          </div>
        )}
      </div>

      {loadError && (
        <div className="error-banner" style={{ marginTop: 16 }}>
          Couldn't reach the API: {loadError}. Make sure the backend is
          running on the configured URL.
        </div>
      )}

      <div className="chart-body">
        <SymptomPicker
          symptoms={symptoms}
          cities={cities}
          selected={selected}
          onToggle={toggleSymptom}
          onRemove={removeSymptom}
          city={city}
          onCityChange={setCity}
          onSubmit={runDiagnosis}
          loading={loading}
        />
        <ResultPanel result={result} error={error} />
      </div>
    </div>
  );
}
