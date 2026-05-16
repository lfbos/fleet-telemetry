import { render, screen } from '@testing-library/react'
import { Provider } from 'react-redux'
import { describe, expect, it } from 'vitest'

import { App } from './App'
import { store } from './app/store'

describe('App', () => {
  it('renders the title', () => {
    render(
      <Provider store={store}>
        <App />
      </Provider>,
    )
    expect(
      screen.getByRole('heading', { name: /fleet telemetry/i, level: 1 }),
    ).toBeInTheDocument()
  })
})
