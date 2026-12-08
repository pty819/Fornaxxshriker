// Sphinx 9.1 indexes Chinese with jieba, but its search template refers to a
// ChineseStemmer which is absent from the generated Snowball JavaScript.
if (typeof window.ChineseStemmer !== "function") {
    window.ChineseStemmer = class {
        stemWord(word) {
            if (/\p{Script=Han}/u.test(word) || typeof window.EnglishStemmer !== "function") {
                return word;
            }
            return new window.EnglishStemmer().stemWord(word);
        }
    };
}
