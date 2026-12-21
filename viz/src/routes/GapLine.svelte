<script>
  // A monthly <Line> that breaks at holes in the data and marks any reading
  // stranded between two holes with a dot.
  import { Line, Dot } from 'svelteplot';
  import { breakGaps, isolatedPoints } from './gaps.js';

  let { data, x = 'date', y = 'value', stroke, ...rest } = $props();

  const isolated = $derived(isolatedPoints(data));
</script>

<Line data={breakGaps(data)} {x} {y} {stroke} {...rest} />
{#if isolated.length}
  <Dot data={isolated} {x} {y} fill={stroke} {stroke} r={2} />
{/if}
