export interface PageSelection {
  page: number;
  pageSize: number;
}

export interface PageResult<T> extends PageSelection {
  items: T[];
  total: number;
}

export function normalizePageSelection(page: number, pageSize: number): PageSelection {
  if (!Number.isFinite(page) || !Number.isFinite(pageSize)) {
    throw new Error("Page and page size must be finite numbers.");
  }
  return {
    page: Math.max(1, Math.floor(page)),
    pageSize: Math.max(1, Math.floor(pageSize)),
  };
}

export function paginateItems<T>(items: readonly T[], selection: PageSelection): PageResult<T> {
  const normalized = normalizePageSelection(selection.page, selection.pageSize);
  const start = (normalized.page - 1) * normalized.pageSize;
  return {
    items: items.slice(start, start + normalized.pageSize),
    page: normalized.page,
    pageSize: normalized.pageSize,
    total: items.length,
  };
}
