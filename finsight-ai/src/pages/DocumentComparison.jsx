import { useState } from 'react'
import {
  GitCompare,
  RotateCcw,
  Loader2,
  Search,
  FileText,
  Sparkles,
  TrendingUp,
  BarChart3,
} from 'lucide-react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'

import { compareDocuments } from '../services/comparisonService.js'
import { searchDocuments } from '../services/documentSearchService.js'
import { useApp } from '../hooks/useApp.jsx'

function formatValue(value, unit) {
  if (value === null || value === undefined) return 'N/A'

  const number = Number(value)

  if (!Number.isFinite(number)) return String(value)

  const formatted = number.toLocaleString('en-US', {
    maximumFractionDigits: 2,
  })

  if (unit === 'USD_million') return `$${formatted} million`
  if (unit === 'EUR_million') return `€${formatted} million`
  if (unit === 'GBP_million') return `£${formatted} million`
  if (unit === 'INR_million') return `₹${formatted} million`
  if (unit === 'percent') return `${formatted}%`

  return formatted
}

function formatDifference(value, unit) {
  if (value === null || value === undefined) return 'N/A'

  const formatted = Number(value).toLocaleString('en-US', {
    maximumFractionDigits: 2,
  })

  if (unit === 'percent') return `${formatted} percentage points`

  return `${formatted}${unit === 'USD_million' ? ' million' : ''}`
}

function statusClass(status) {
  if (status === 'available') return 'ok'
  if (status === 'incompatible_units') return 'wn'
  return 'er'
}

function chartRows(dataset) {
  if (!dataset?.company_a || !dataset?.company_b) return []

  return (dataset.years || [])
    .map((year, index) => ({
      year,
      [dataset.company_a.name]: dataset.company_a.values[index],
      [dataset.company_b.name]: dataset.company_b.values[index],
    }))
    .filter((row) => {
      const valueA = row[dataset.company_a.name]
      const valueB = row[dataset.company_b.name]

      return (
        valueA !== null &&
        valueA !== undefined &&
        Number.isFinite(Number(valueA)) &&
        valueB !== null &&
        valueB !== undefined &&
        Number.isFinite(Number(valueB))
      )
    })
}

function SourceEvidence({ evidence, company }) {
  if (!evidence) return <p className="muted sm">No source evidence available.</p>

  return (
    <div className="kpi" style={{ marginTop: 8 }}>
      <strong className="sm">{company}</strong>
      <p className="muted sm">
        Source: {evidence.source_filename || 'Unknown source'}
      </p>
      <p className="muted sm">
        Chunk ID: {evidence.chunk_id ?? 'Unavailable'}
      </p>
      <p className="sm">
        {evidence.evidence || 'No supporting text available.'}
      </p>
    </div>
  )
}

function ComparisonChart({ dataset }) {
  if (!dataset) return null

  const rows = chartRows(dataset)

  if (rows.length === 0) return null

  return (
    <section className="card extract-section comparison-chart-card">
      <h3>
        <TrendingUp size={19} />
        {dataset.metric}
      </h3>

      {dataset.unit && (
        <p className="muted sm">
          Unit: {dataset.unit}
        </p>
      )}

      <div className="comparison-chart-canvas">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={rows}
            margin={{ top: 12, right: 16, left: 8, bottom: 8 }}
          >
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="year" />
            <YAxis />
            <Tooltip
              formatter={(value) => formatValue(value, dataset.unit)}
            />
            <Legend />
            <Bar
              dataKey={dataset.company_a.name}
              fill="#3b82f6"
              radius={[5, 5, 0, 0]}
            />
            <Bar
              dataKey={dataset.company_b.name}
              fill="#10b981"
              radius={[5, 5, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}

function ComparisonTable({ rows, title }) {
  const visibleRows = (rows || []).filter((item) => {
    const validA =
      item.company_a !== null &&
      item.company_a !== undefined &&
      Number.isFinite(Number(item.company_a))

    const validB =
      item.company_b !== null &&
      item.company_b !== undefined &&
      Number.isFinite(Number(item.company_b))

    const validDifference =
      item.difference !== null &&
      item.difference !== undefined &&
      Number.isFinite(Number(item.difference))

    return validA && validB && validDifference &&
      item.status !== 'incompatible_units'
  })

  if (visibleRows.length === 0) return null

  return (
    <section className="card extract-section">
      <h3>{title}</h3>

      <div className="tablewrap extract-table-wrap">
        <table className="extract-table">
          <thead>
            <tr>
              <th>Metric</th>
              <th>Year</th>
              <th>Company A</th>
              <th>Company B</th>
              <th>Difference</th>
            </tr>
          </thead>

          <tbody>
            {visibleRows.map((item, index) => (
              <tr
                key={`${item.metric}-${item.financial_year}-${index}`}
              >
                <td><strong>{item.metric}</strong></td>
                <td>{item.financial_year}</td>
                <td>{formatValue(item.company_a, item.unit)}</td>
                <td>{formatValue(item.company_b, item.unit)}</td>
                <td>{formatDifference(item.difference, item.unit)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default function DocumentComparison() {
  const { toast } = useApp()

  // Real company comparison state
  const [companyA, setCompanyA] = useState('Amazon')
  const [companyB, setCompanyB] = useState('Apple')
  const [busy, setBusy] = useState(false)
  const [pct, setPct] = useState(0)
  const [res, setRes] = useState(null)
  const [compareError, setCompareError] = useState('')

  // Existing AI document search state
  const [question, setQuestion] = useState('')
  const [company, setCompany] = useState('all')
  const [searchBusy, setSearchBusy] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [searchRes, setSearchRes] = useState(null)

  const run = async () => {
    if (companyA === companyB) {
      setCompareError('Please select two different companies.')
      return
    }

    setBusy(true)
    setRes(null)
    setCompareError('')
    setPct(0)

    try {
      const data = await compareDocuments(companyA, companyB, setPct)
      setRes(data)
      toast('Financial comparison completed successfully.', 'success')
    } catch (error) {
      setCompareError(
        error.message ||
          'Comparison failed. Check whether the Python API is running.'
      )
      toast('Financial comparison failed.', 'error')
    } finally {
      setBusy(false)
    }
  }

  const reset = () => {
    setRes(null)
    setPct(0)
    setCompareError('')
  }

  // Existing real Document Agent search
  const runSearch = async (event) => {
    event.preventDefault()

    if (!question.trim()) {
      setSearchError('Please enter a question about the financial reports.')
      return
    }

    setSearchBusy(true)
    setSearchError('')
    setSearchRes(null)

    try {
      const data = await searchDocuments(question, company)
      setSearchRes(data)
    } catch (error) {
      setSearchError(
        error.message ||
          'Unable to search documents. Check whether the Python API is running.'
      )
    } finally {
      setSearchBusy(false)
    }
  }

  return (
    <>
      <div className="head">
        <div>
          <h1>Financial Company Comparison</h1>
          <p className="muted">
            Compare extracted financial information, trends and performance
            using the Comparison Agent.
          </p>
        </div>
      </div>

      {/* Real financial comparison */}
      <section className="card comparison-toolbar" style={{ marginTop: 20 }}>
        <div className="row gap">
          <div className="ico c">
            <GitCompare size={20} />
          </div>
          <div>
            <h3>Compare Financial Companies</h3>
            <p className="muted sm">
              Compare preloaded annual-report extraction data using the
              financial comparison engine.
            </p>
          </div>
        </div>

        <div className="comparison-selectors">
          <div className="field">
            <label htmlFor="company-a">Company A</label>
            <select
              id="company-a"
              value={companyA}
              disabled={busy}
              onChange={(event) => {
                setCompanyA(event.target.value)
                setRes(null)
                setCompareError('')
              }}
              style={{ width: '100%' }}
            >
              <option value="Amazon">Amazon</option>
              <option value="Apple">Apple</option>
            </select>
          </div>

          <div className="field">
            <span className="comparison-vs">VS</span>\n            <label htmlFor="company-b">Company B</label>
            <select
              id="company-b"
              value={companyB}
              disabled={busy}
              onChange={(event) => {
                setCompanyB(event.target.value)
                setRes(null)
                setCompareError('')
              }}
              style={{ width: '100%' }}
            >
              <option value="Amazon">Amazon</option>
              <option value="Apple">Apple</option>
            </select>
          </div>
        </div>

        <div className="comparison-actions">
          <button
            className="btn pri"
            disabled={busy || companyA === companyB}
            onClick={run}
          >
            {busy ? (
              <Loader2 size={16} className="spin" />
            ) : (
              <GitCompare size={16} />
            )}
            {busy ? 'Comparing...' : 'Compare Companies'}
          </button>

          <button
            className="btn"
            onClick={reset}
            disabled={busy || (!res && !compareError)}
          >
            <RotateCcw size={16} />
            Reset Results
          </button>
        </div>

        {busy && (
          <div style={{ marginTop: 20 }}>
            <div className="row between sm">
              <span>Processing financial comparison...</span>
              <span>{pct}%</span>
            </div>
            <div className="bar-track">
              <div style={{ width: `${pct}%` }} />
            </div>
          </div>
        )}

        {compareError && (
          <div className="demo-note" role="alert" style={{ marginTop: 16 }}>
            {compareError}
          </div>
        )}
      </section>

      {/* Real comparison results */}
      {res && (
        <div className="fade" style={{ marginTop: 24 }}>
          <div className="row between wrap gap">
            <div>
              <h2>Comparison Results</h2>
              <p className="muted sm">
                {res.company_a} vs {res.company_b}
              </p>
            </div>
            <span className="badge ok">
              {res.status || 'success'}
            </span>
          </div>

          <div className="grid g3">
            <div className="card kpi">
              <span className="muted sm">Company A</span>
              <h3>{res.company_a}</h3>
            </div>
            <div className="card kpi">
              <span className="muted sm">Company B</span>
              <h3>{res.company_b}</h3>
            </div>
            <div className="card kpi">
              <span className="muted sm">Financial years</span>
              <h3>{res.financial_years?.length || 0}</h3>
              <p className="muted sm">
                {res.financial_years?.join(', ') || 'None available'}
              </p>
            </div>
          </div>

          <ComparisonTable
            rows={res.financial_comparisons}
            title="Financial Metrics Comparison"
          />

          <div className="comparison-chart-grid">
            {(res.chart_data || []).map((dataset, index) => (
              <ComparisonChart
                key={`${dataset.metric}-${index}`}
                dataset={dataset}
              />
            ))}
          </div>

          <ComparisonTable
            rows={res.ratio_comparisons}
            title="Financial Ratios Comparison"
          />

          {res.ratio_chart_data?.length > 0 && (
            <>
              <h2 style={{ marginTop: 24 }}>
                Financial Ratio Charts
              </h2>
              <div className="comparison-chart-grid">
                {res.ratio_chart_data.map((dataset, index) => (
                  <ComparisonChart
                    key={`${dataset.metric}-${index}`}
                    dataset={dataset}
                  />
                ))}
              </div>
            </>
          )}

          {/* Yearly trends */}
          <section className="card" style={{ marginTop: 20 }}>
            <h3>
              <TrendingUp size={19} /> Yearly Financial Trends
            </h3>

            {!res.yearly_trends ||
            Object.keys(res.yearly_trends).length === 0 ? (
              <p className="muted">No yearly trend data available.</p>
            ) : (
              Object.entries(res.yearly_trends).map(([companyName, metrics]) => (
                <div key={companyName} style={{ marginTop: 16 }}>
                  <h4>{companyName}</h4>

                  {Object.entries(metrics || {}).map(([metric, points]) => {
                    const trendRows = Array.isArray(points)
                      ? points
                      : Object.entries(points || {}).map(([year, value]) => ({
                          year,
                          value,
                        }))

                    return (
                      <details key={metric}>
                        <summary>{metric}</summary>
                        {trendRows.length === 0 ? (
                          <p className="muted sm">No trend values available.</p>
                        ) : (
                          <div className="tablewrap">
                            <table>
                              <thead>
                                <tr>
                                  <th>Year</th>
                                  <th>Value</th>
                                  <th>Growth</th>
                                </tr>
                              </thead>
                              <tbody>
                                {trendRows.map((point, index) => (
                                  <tr key={`${metric}-${index}`}>
                                    <td>
                                      {point.financial_year ||
                                        point.year ||
                                        point.fiscal_year ||
                                        'N/A'}
                                    </td>
                                    <td>
                                      {formatValue(
                                        point.value ?? point.normalized_value,
                                        point.unit
                                      )}
                                    </td>
                                    <td>
                                      {point.growth_percentage ??
                                        point.percentage_growth ??
                                        point.growth ??
                                        'N/A'}
                                      {typeof (
                                        point.growth_percentage ??
                                        point.percentage_growth ??
                                        point.growth
                                      ) === 'number'
                                        ? '%'
                                        : ''}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </details>
                    )
                  })}
                </div>
              ))
            )}
          </section>

          {/* Generated insights */}
          <section className="card" style={{ marginTop: 20 }}>
            <h3>
              <Sparkles size={19} /> Financial Insights
            </h3>

            {!res.insights?.length ? (
              <p className="muted">
                No insights could be generated from the available data.
              </p>
            ) : (
              <ol>
                {res.insights.map((insight, index) => (
                  <li key={`${insight.metric}-${insight.financial_year}-${index}`}>
                    <p>{insight.message}</p>
                  </li>
                ))}
              </ol>
            )}
          </section>

          {/* Source evidence */}
          <section className="card" style={{ marginTop: 20 }}>
            <h3>
              <FileText size={19} /> Source Evidence
            </h3>
            <p className="muted sm">
              Supporting information retrieved from the extracted annual
              reports.
            </p>

            {[...(res.financial_comparisons || []), ...(res.ratio_comparisons || [])]
              .map((item, index) => (
                <details key={`${item.metric}-${item.financial_year}-${index}`}>
                  <summary>
                    {item.metric} — {item.financial_year}
                  </summary>

                  <SourceEvidence
                    evidence={item.evidence?.company_a}
                    company={res.company_a}
                  />

                  <SourceEvidence
                    evidence={item.evidence?.company_b}
                    company={res.company_b}
                  />
                </details>
              ))}
          </section>
        </div>
      )}

      {/* Existing AI Financial Document Search */}
      <section className="card" style={{ marginTop: 28, marginBottom: 20 }}>
        <div className="row gap">
          <div className="ico c">
            <Sparkles size={20} />
          </div>
          <div>
            <h3>AI Financial Document Search</h3>
            <p className="muted sm">
              Ask questions and retrieve relevant passages from indexed annual
              reports using semantic search.
            </p>
          </div>
        </div>

        <form onSubmit={runSearch}>
          <div className="field" style={{ marginTop: 18 }}>
            <label htmlFor="ai-question">Your question</label>
            <div className="inp-wrap">
              <input
                id="ai-question"
                type="text"
                placeholder="e.g. What are Amazon's major business risks?"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                maxLength={1000}
                disabled={searchBusy}
              />
            </div>
          </div>

          <div className="field">
            <label htmlFor="ai-company">Search company</label>
            <select
              id="ai-company"
              value={company}
              onChange={(event) => setCompany(event.target.value)}
              disabled={searchBusy}
              style={{ width: '100%' }}
            >
              <option value="all">All companies</option>
              <option value="Amazon">Amazon</option>
              <option value="Apple">Apple</option>
            </select>
          </div>

          <button
            className="btn pri"
            type="submit"
            disabled={searchBusy || !question.trim()}
          >
            {searchBusy ? (
              <Loader2 size={16} className="spin" />
            ) : (
              <Search size={16} />
            )}
            {searchBusy ? 'Searching reports...' : 'Search Documents'}
          </button>
        </form>

        {searchBusy && (
          <p className="muted sm" style={{ marginTop: 14 }}>
            Searching the indexed financial documents. This may take a moment.
          </p>
        )}

        {searchError && (
          <div className="demo-note" role="alert" style={{ marginTop: 16 }}>
            {searchError}
          </div>
        )}

        {searchRes && (
          <div className="fade" style={{ marginTop: 24 }}>
            <div className="row between wrap gap">
              <div>
                <h3>Search Results</h3>
                <p className="muted sm">
                  Question: {searchRes.question}
                </p>
              </div>
              <span className="badge ok">
                {searchRes.count} passages found
              </span>
            </div>

            <p className="muted sm">
              Source scope: {searchRes.company}
            </p>

            {searchRes.results.length === 0 ? (
              <p className="muted">
                No matching passages were found. Try a different question.
              </p>
            ) : (
              <div className="grid">
                {searchRes.results.map((item, index) => (
                  <article
                    className="card"
                    key={`${item.source}-${item.chunk_id}-${index}`}
                  >
                    <div className="row between wrap gap">
                      <div className="row gap">
                        <FileText size={18} color="var(--c)" />
                        <strong className="sm">{item.source}</strong>
                      </div>
                      <span className="badge">
                        Result {index + 1}
                      </span>
                    </div>

                    <p className="muted sm">
                      Chunk ID: {item.chunk_id}
                    </p>

                    <p style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
                      {item.text}
                    </p>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}
      </section>
    </>
  )
}
