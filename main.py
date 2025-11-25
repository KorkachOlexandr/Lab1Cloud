from Pyro4 import expose
import time


class Solver:
    def __init__(self, workers=None, input_file_name=None, output_file_name=None):
        self.input_file_name = input_file_name
        self.output_file_name = output_file_name
        self.workers = workers

    def solve(self):
        start_time = time.time()

        text = self.read_input()
        words = text.split()
        step = int(len(words) / len(self.workers))

        map_start = time.time()
        mapped = []
        for i in range(len(self.workers)):
            start = i * step
            end = (i + 1) * step if i < len(self.workers) - 1 else len(words)
            chunk = words[start:end]
            mapped.append(self.workers[i].count_words(chunk, i))
        map_end = time.time()

        reduce_start = time.time()
        total = {}
        worker_stats = []
        for m in mapped:
            result = m.value
            word_counts = result['counts']
            worker_stats.append(result['stats'])
            for word, count in word_counts.items():
                total[word] = total.get(word, 0) + count
        reduce_end = time.time()

        end_time = time.time()

        timing = {
            'total': end_time - start_time,
            'map_phase': map_end - map_start,
            'reduce_phase': reduce_end - reduce_start,
            'workers_used': len(self.workers)
        }

        self.write_output(total, worker_stats, timing)

    @staticmethod
    @expose
    def count_words(chunk, worker_id):
        counts = {}
        for word in chunk:
            word = word.lower().strip('.,!?";:')
            if word:
                counts[word] = counts.get(word, 0) + 1

        return {
            'counts': counts,
            'stats': {
                'worker_id': worker_id,
                'chunk_size': len(chunk),
                'unique_words': len(counts),
                'total_words': sum(counts.values())
            }
        }

    def read_input(self):
        f = open(self.input_file_name, 'r')
        return f.read()

    def write_output(self, result, stats, timing):
        f = open(self.output_file_name, 'w')

        f.write('=== TIMING ===\n')
        f.write('Total time: %.3f seconds\n' % timing['total'])
        f.write('Map phase: %.3f seconds\n' % timing['map_phase'])
        f.write('Reduce phase: %.3f seconds\n' % timing['reduce_phase'])
        f.write('Workers used: %d\n\n' % timing['workers_used'])

        f.write('=== WORKER STATISTICS ===\n')
        for s in stats:
            f.write('Worker %d: processed %d words, found %d unique, counted %d total\n' %
                    (s['worker_id'], s['chunk_size'], s['unique_words'], s['total_words']))
        f.write('\n=== TOP 50 WORDS ===\n')

        sorted_items = sorted(result.items(), key=lambda x: x[1], reverse=True)
        for word, count in sorted_items[:50]:
            f.write(word + ': ' + str(count) + '\n')
        f.close()