import { useSearchParams } from 'react-router-dom'
import { useCallback } from 'react'

export function useRedirectParam() {
  const [searchParams, setSearchParams] = useSearchParams()

  const getRedirect = useCallback((): string | null => {
    return searchParams.get('redirect')
  }, [searchParams])

  const clearRedirect = useCallback(() => {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      next.delete('redirect')
      return next
    })
  }, [setSearchParams])

  return { getRedirect, clearRedirect }
}
