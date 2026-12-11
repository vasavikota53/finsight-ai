const API_BASE_URL = 'http://127.0.0.1:8000'

export async function compareDocuments(companyA, companyB, onProgress = () => {}) {
  onProgress(20)

  const response = await fetch(`${API_BASE_URL}/api/compare`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      company_a: companyA,
      company_b: companyB,
    }),
  })

  onProgress(80)

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Financial comparison failed.')
  }

  onProgress(100)

  return data
}
