import { useEffect, useState } from 'react';
import { AdminApi } from '../api/client';

// Loads admin merchant groups once and renders a <select>. Exposes the loaded
// list via onLoaded for callers that need names elsewhere.
export function useAdminGroups() {
  const [groups, setGroups] = useState([]);
  const [error, setError] = useState('');
  useEffect(() => {
    (async () => {
      try {
        setGroups(await AdminApi.listGroups());
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);
  return { groups, error };
}

export default function GroupSelect({ value, onChange, groups, includeAll, allLabel = 'All groups', ...rest }) {
  return (
    <select className="input" value={value} onChange={(e) => onChange(e.target.value)} {...rest}>
      <option value="">{includeAll ? allLabel : 'Select a group…'}</option>
      {groups.map((g) => (
        <option key={g.id} value={g.id}>
          {g.name}
        </option>
      ))}
    </select>
  );
}
