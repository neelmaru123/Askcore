/**
 * @param {string} beginWord
 * @param {string} endWord
 * @param {string[]} wordList
 * @return {number}
 */
var ladderLength = function (beginWord, endWord, wordList) {
    // 1. Convert wordList to a Set for O(1) lookups
    const wordSet = new Set(wordList);

    // Early exit if endWord is not present in the dictionary
    if (!wordSet.has(endWord)) return 0;

    // 2. Queue stores elements as [currentWord, distance]
    const queue = [[beginWord, 1]];

    const alphabet = 'abcdefghijklmnopqrstuvwxyz';

    // 3. Standard BFS loop
    while (queue.length > 0) {
        const [currentWord, distance] = queue.shift();

        // If we reached the target word, return the sequence length
        if (currentWord === endWord) {
            return distance;
        }

        const wordArr = currentWord.split('');

        // Generate all valid 1-letter transformations
        for (let i = 0; i < wordArr.length; i++) {
            const originalChar = wordArr[i];

            for (let j = 0; j < alphabet.length; j++) {
                const char = alphabet[j];
                if (char === originalChar) continue;

                wordArr[i] = char;
                const candidate = wordArr.join('');

                // If candidate is in wordSet, it's a valid next word
                if (wordSet.has(candidate)) {
                    // Remove from set immediately so it isn't visited again
                    wordSet.delete(candidate);

                    queue.push([candidate, distance + 1]);
                }
            }

            // Restore the original character for the next position check
            wordArr[i] = originalChar;
        }
    }

    // If queue empties without reaching endWord, no transformation exists
    return 0;
};