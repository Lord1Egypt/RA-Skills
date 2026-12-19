package main

import (
	"archive/zip"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

func main() {
	if len(os.Args) != 7 {
		fmt.Fprintln(os.Stderr, "usage: go run scripts/package-windows.go <multi|single> <app> <raw_version> <wake_output> <wake_profile> <wake_build_dir>")
		os.Exit(2)
	}
	mode, app, raw, wakeOutput, wakeProfile, wakeBuildDir := os.Args[1], os.Args[2], os.Args[3], os.Args[4], os.Args[5], os.Args[6]
	must(os.MkdirAll("release", 0o755))
	for _, arch := range arches(mode, wakeProfile, wakeBuildDir, "windows") {
		srcDir := wakeOutput
		if mode != "single" {
			srcDir = filepath.Join(wakeOutput, "windows-"+arch)
		}
		copyFirst(filepath.Join("release", fmt.Sprintf("%s-%s-windows-%s-installer.exe", app, raw, arch)), srcDir, "*installer.signed.exe", "*installer.exe.signed", "*installer.exe")
		copyFirst(filepath.Join("release", fmt.Sprintf("%s-%s-windows-%s.msix", app, raw, arch)), srcDir, "*.msix.signed", "*.signed.msix", "*.msix")

		artDir := filepath.Join(wakeBuildDir, wakeProfile, "windows-"+arch, "artifacts")
		if st, err := os.Stat(filepath.Join(artDir, app+".exe")); err == nil && !st.IsDir() {
			must(zipEntry(filepath.Join("release", fmt.Sprintf("updater-%s-%s-windows-%s.zip", app, raw, arch)), artDir, app+".exe"))
		}
	}
}

func arches(mode, profile, buildDir, goos string) []string {
	all := []string{"amd64", "arm64"}
	if mode != "single" {
		return all
	}
	switch {
	case strings.HasSuffix(profile, "-amd64"):
		return []string{"amd64"}
	case strings.HasSuffix(profile, "-arm64"):
		return []string{"arm64"}
	}
	var found []string
	for _, a := range all {
		if st, err := os.Stat(filepath.Join(buildDir, profile, goos+"-"+a, "artifacts")); err == nil && st.IsDir() {
			found = append(found, a)
		}
	}
	if len(found) == 0 {
		return all
	}
	return found
}

func copyFirst(dst, dir string, patterns ...string) {
	for _, pat := range patterns {
		matches, _ := filepath.Glob(filepath.Join(dir, pat))
		for _, src := range matches {
			st, err := os.Stat(src)
			if err != nil || st.IsDir() {
				continue
			}
			in, err := os.Open(src)
			must(err)
			out, err := os.Create(dst)
			must(err)
			_, err = io.Copy(out, in)
			in.Close()
			must(out.Close())
			must(err)
			return
		}
	}
}

func zipEntry(dst, baseDir, entry string) error {
	if err := os.MkdirAll(filepath.Dir(dst), 0o755); err != nil {
		return err
	}
	f, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer f.Close()
	zw := zip.NewWriter(f)
	src := filepath.Join(baseDir, entry)
	info, err := os.Stat(src)
	if err != nil {
		return err
	}
	hdr, err := zip.FileInfoHeader(info)
	if err != nil {
		return err
	}
	hdr.Name = filepath.ToSlash(entry)
	hdr.Method = zip.Deflate
	w, err := zw.CreateHeader(hdr)
	if err != nil {
		return err
	}
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	if _, err := io.Copy(w, in); err != nil {
		return err
	}
	return zw.Close()
}

func must(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
