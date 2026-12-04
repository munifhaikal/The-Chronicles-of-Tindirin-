export interface RankTitleMeta {
  title: string
  badgeClass: string
}

export function getRankTitle(
  rank: number | null | undefined,
  totalScore: number | null | undefined,
): RankTitleMeta {
  if (!totalScore || totalScore <= 0 || !rank) {
    return { title: 'Knight', badgeClass: 'pill' }
  }
  if (rank === 1) {
    return { title: 'King', badgeClass: 'pill pill-warn' }
  }
  if (rank === 2) {
    return { title: 'Arch Duke', badgeClass: 'pill pill-arcane' }
  }
  if (rank === 3) {
    return { title: 'Duke', badgeClass: 'pill pill-danger' }
  }
  if (rank <= 5) {
    return { title: 'General', badgeClass: 'pill pill-accent' }
  }
  if (rank <= 10) {
    return { title: 'Captain', badgeClass: 'pill' }
  }
  return { title: 'Knight', badgeClass: 'pill' }
}
