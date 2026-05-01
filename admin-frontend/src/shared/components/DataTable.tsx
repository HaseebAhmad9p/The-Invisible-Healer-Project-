import { ReactNode } from 'react';
import { Input } from '@/shared/components/ui/input';
import { Button } from '@/shared/components/ui/button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table';
import { Checkbox } from '@/shared/components/ui/checkbox';
import { Search, Plus, Loader2 } from 'lucide-react';

interface Column<T> {
  key: string;
  header: string;
  render?: (item: T) => ReactNode;
  className?: string;
}

interface DataTableProps<T> {
  data: T[];
  columns: Column<T>[];
  searchPlaceholder?: string;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
  onAdd?: () => void;
  addLabel?: string;
  loading?: boolean;
  emptyMessage?: string;
  emptyDescription?: string;
  selectedIds?: string[];
  onSelectChange?: (ids: string[]) => void;
  getItemId?: (item: T) => string;
  actions?: (item: T) => ReactNode;
}

export function DataTable<T>({
  data,
  columns,
  searchPlaceholder = 'Search...',
  searchValue = '',
  onSearchChange,
  onAdd,
  addLabel = 'Add new',
  loading = false,
  emptyMessage = 'No records found',
  emptyDescription = 'Create your first entry to get started.',
  selectedIds = [],
  onSelectChange,
  getItemId,
  actions,
}: DataTableProps<T>) {
  const handleSelectAll = (checked: boolean) => {
    if (onSelectChange && getItemId) {
      onSelectChange(checked ? data.map(getItemId) : []);
    }
  };

  const handleSelectItem = (id: string, checked: boolean) => {
    if (onSelectChange) {
      onSelectChange(
        checked
          ? [...selectedIds, id]
          : selectedIds.filter((selectedId) => selectedId !== id)
      );
    }
  };

  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
        <div className="relative w-full sm:w-80">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder={searchPlaceholder}
            value={searchValue}
            onChange={(e) => onSearchChange?.(e.target.value)}
            className="pl-9 bg-secondary/50"
          />
        </div>

        {onAdd && (
          <Button onClick={onAdd} className="gold-gradient text-primary-foreground">
            <Plus className="w-4 h-4 mr-2" />
            {addLabel}
          </Button>
        )}
      </div>

      {/* Table */}
      <div className="rounded-lg border border-border overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50 hover:bg-muted/50">
              {onSelectChange && getItemId && (
                <TableHead className="w-12">
                  <Checkbox
                    checked={allSelected}
                    onCheckedChange={handleSelectAll}
                    aria-label="Select all"
                    className={someSelected ? 'data-[state=checked]:bg-primary' : ''}
                  />
                </TableHead>
              )}
              {columns.map((column) => (
                <TableHead key={column.key} className={column.className}>
                  {column.header}
                </TableHead>
              ))}
              {actions && <TableHead className="w-24">Actions</TableHead>}
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell
                  colSpan={columns.length + (onSelectChange ? 1 : 0) + (actions ? 1 : 0)}
                  className="h-32"
                >
                  <div className="flex items-center justify-center">
                    <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
                  </div>
                </TableCell>
              </TableRow>
            ) : data.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={columns.length + (onSelectChange ? 1 : 0) + (actions ? 1 : 0)}
                  className="h-32"
                >
                  <div className="flex flex-col items-center justify-center text-center">
                    <p className="text-muted-foreground font-medium">{emptyMessage}</p>
                    <p className="text-sm text-muted-foreground/70 mt-1">{emptyDescription}</p>
                  </div>
                </TableCell>
              </TableRow>
            ) : (
              data.map((item, index) => {
                const itemId = getItemId?.(item) || String(index);
                const isSelected = selectedIds.includes(itemId);

                return (
                  <TableRow
                    key={itemId}
                    className={isSelected ? 'bg-accent/50' : ''}
                  >
                    {onSelectChange && getItemId && (
                      <TableCell>
                        <Checkbox
                          checked={isSelected}
                          onCheckedChange={(checked) =>
                            handleSelectItem(itemId, checked as boolean)
                          }
                          aria-label="Select row"
                        />
                      </TableCell>
                    )}
                    {columns.map((column) => (
                      <TableCell key={column.key} className={column.className}>
                        {column.render
                          ? column.render(item)
                          : (item as Record<string, unknown>)[column.key] as ReactNode}
                      </TableCell>
                    ))}
                    {actions && <TableCell>{actions(item)}</TableCell>}
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
